"""Central metric analytics engine. Dashboard domain APIs stay; this is the generic path."""
from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any

from analytics import (
    ARTICLE_SHARE,
    _district_breakdown_row,
    _division_rollup,
    _filter_trend_fy,
    _metric_rank_key,
    _pct,
    _run_rate,
    _scale_trend,
    _sro_breakdown_row,
    _urban_rural,
)
from mis import _aggregate, query_match
from sro_scope import sro_mongo_or, sro_tokens
from agg_cache import cache_get, cache_key, cache_set
from config.kpi_governance import OVERLAY_HOLD_IDS, collision_for, collision_tile_meta
from rev_reg import (
    article_rows,
    compare_pack,
    decompose_change,
    enrich_series,
    facts_kpis_from_aggregate,
    heatmap_district_article,
    mutation_funnel,
    property_mix_from_docs,
    sample_transactions,
    scale_snap,
    waterfall_from_snap,
)
from ops import (
    ageing_from_facts,
    ageing_from_snap,
    age_heatmap,
    breach_queue,
    case_in_age_bucket,
    burn_down,
    case_timeline,
    concentration,
    counter_heatmap,
    demand_capacity,
    division_ops_rows,
    facts_ops_from_aggregate,
    group_counts,
    inflow_outflow,
    mask_case,
    monthly_ops_series,
    ops_geo_value,
    redistribute_descriptive,
    rejection_pareto,
    refund_amount_waterfall,
    refund_stage_funnel,
    REFUND_STAGES,
    refund_status_rows,
    clarification_loop_rows,
    officer_concentration,
    scale_ops_snap,
    service_funnel,
    simulate_office,
    slot_heatmap,
    sro_metric_value,
    stage_duration_waterfall,
    wait_boxplot,
    wait_histogram,
    workload_rows,
)
from risk_net import (
    REVIEW_STATUS_MAP,
    centrality_ranking,
    community_clusters,
    confidence_histogram,
    cycle_flags,
    division_rsk_rows,
    entity_rows,
    explainability,
    exposure_pareto,
    facts_rsk_from_aggregate,
    filter_networks,
    filter_risk_cases,
    fp_trend,
    geo_concentration,
    investigative_pack,
    leakage_waterfall,
    mask_network,
    mask_risk_case,
    monthly_rsk_series,
    network_driver_rows,
    network_heatmap,
    network_queue,
    overlay_from_cases,
    overlay_from_networks,
    reason_heatmap,
    reason_pareto,
    recovery_pipeline,
    recovery_trend,
    relationship_rows,
    review_queue,
    risk_funnel,
    rsk_geo_value,
    score_histogram,
    shared_identifier_rows,
    transaction_rows,
    validate_review_decision,
)
from cit_pay_asr import (
    asr_confidence_histogram,
    asr_geo_value,
    asr_price_histogram,
    asr_scatter,
    call_driver_rows,
    channel_mix,
    comparable_rows,
    csat_series,
    facts_pay_from_aggregate,
    friction_heatmap,
    grievance_lifecycle,
    grievance_queue,
    journey_funnel,
    language_rows,
    overlay_from_citizen,
    overlay_from_zones,
    paid_not_defaced_queue,
    pay_count_from_facts,
    payment_chain_funnel,
    recon_waterfall,
    simulate_asr,
    stage_conversion,
    zone_rows,
)
from sys_dqa import (
    connector_scorecard,
    dependency_rows,
    facts_dqa_from_aggregate,
    field_completeness,
    incident_queue,
    lineage_chain,
    overlay_from_ops,
    quality_heatmap,
)
from audit import log_event
from certify import compute_kpi_snapshot
from metric_errors import (
    CalculationFailure,
    InvalidFilter,
    UnauthorizedMetric,
    UnauthorizedScope,
    UnknownMetric,
)
from metric_pack import identity_pairs, render_pack, table_rows
from metric_query import FY_RE, MetricQuery, enforce_scope, parse_metric_query
from metric_registry import (
    get_governed_metric,
    is_known,
    known_ids,
    module_for,
    resolve_metric_id,
)
from metrics import CERTIFIED_AS_OF, stamp_kpis
from rbac import can, effective_scope, filter_districts, filter_sros, require_perm
from copilot import complete_mistral, merge_live_narrative
from cases import CreateCase, create_case_doc
from semantic.contracts import (
    MetricBreakdownResponse,
    MetricCompareResponse,
    MetricDistributionResponse,
    MetricDriversResponse,
    MetricExceptionResponse,
    MetricEvidenceResponse,
    MetricGeoResponse,
    MetricLineageResponse,
    MetricSeriesResponse,
    MetricSummaryResponse,
)
from semantic.drill import breakdown_dimension
from semantic.format_engine import format_value
from semantic.status_engine import metric_status

EXCEPTIONS_DEFAULT = 25
EXCEPTIONS_MAX = 100


def page_rows(rows, offset: int, limit: int) -> tuple[list, int]:
    seq = list(rows or [])
    return seq[offset:offset + limit], len(seq)


def is_breach_row(row: dict | None) -> bool:
    """SLA-breached / high-score / high-band exception — for pager jump."""
    r = row or {}
    if str(r.get("predicted_breach_band") or "").lower() == "high":
        return True
    if str(r.get("status") or "") in ("Breached", "breached", "At Risk"):
        return True
    left = r.get("remaining_sla")
    if isinstance(left, (int, float)) and left <= 0:
        return True
    score = r.get("score")
    if isinstance(score, (int, float)) and score >= 80:
        return True
    sev = str(r.get("severity") or "").lower()
    if sev == "high" and str(r.get("status") or "") in (
        "Open", "Under Review", "High wait", "Overloaded", "Requires review",
    ):
        return True
    return False


def first_breach_offset(rows, limit: int) -> int | None:
    lim = max(int(limit or 1), 1)
    for i, r in enumerate(rows or []):
        if is_breach_row(r):
            return (i // lim) * lim
    return None


def page_exceptions(rows, offset: int, limit: int) -> tuple[list, int, int | None]:
    seq = list(rows or [])
    breach = first_breach_offset(seq, limit)
    sliced, total = page_rows(seq, offset, limit)
    return sliced, total, breach


def _as_contract(model, payload: dict) -> dict:
    return model.model_validate(payload).model_dump(mode="json")


class MetricService:
    """Lookup, authorize, validate, calculate. One implementation for all metric pages."""

    def __init__(self, database=None):
        self._db = database
        self._defs: dict[str, dict] = {}

    @property
    def db(self):
        if self._db is not None:
            return self._db
        from db import db as _db
        return _db

    def resolve(self, metric_id: str, *, log_alias: bool = False) -> str:
        try:
            canonical = resolve_metric_id(metric_id, log_alias=log_alias)
        except ValueError as exc:
            raise UnknownMetric(str(exc), metric_id=metric_id) from exc
        if not is_known(canonical):
            raise UnknownMetric(f"Unknown metric: {metric_id}", metric_id=metric_id)
        return canonical

    def definition(self, metric_id: str, *, log_alias: bool = False) -> dict:
        canonical = self.resolve(metric_id, log_alias=log_alias)
        rec = self._defs.get(canonical)
        if rec is None:
            rec = get_governed_metric(canonical)
            self._defs[canonical] = rec
        out = copy.deepcopy(rec)
        out["requested_id"] = metric_id
        out["alias_of"] = None if canonical == metric_id else canonical
        out["deprecated_alias"] = canonical != metric_id
        if out["deprecated_alias"]:
            out["deprecation_warning"] = f"{metric_id} is a legacy alias of {canonical}"
        col = collision_for(canonical)
        if col:
            out["collision"] = {
                "status": col.get("status"),
                "canonical_decision": col.get("canonical_decision"),
                "migration_decision": col.get("migration_decision"),
                **collision_tile_meta(canonical),
            }
        if canonical in OVERLAY_HOLD_IDS:
            out["overlay_hold"] = True
        family = out.get("family")
        notes = []
        if canonical == "PAY-01":
            notes.append("PAY-01 is Challans Generated (count). Do not overlay MIS ₹ Cr.")
        if family == "SYS" or canonical == "SYS-01":
            notes.append("Shared statewide. Drill only to connector/system — not district or SRO.")
        if canonical == "RSK-04":
            notes.append("Dual-read: overlay uses risk_score ≥ 80; certify control total still counts score ≥ 80.")
        if family in ("ASR", "ZONE", "PEER", "AREA") or canonical.startswith(("ZONE", "PEER", "AREA")):
            notes.append("ASR grain is district → zone. Do not mint DIV-/DIST-/SRO- catalog IDs.")
        if family == "PEAK":
            notes.append("Peak drill stops at month. Week is not a governed dimension.")
        if notes:
            out["grain_notes"] = notes
        return out

    def authorize(self, user: dict, metric_id: str, action: str = "read") -> dict:
        rec = self.definition(metric_id, log_alias=False)
        mod = rec.get("module") or module_for(rec["id"])
        if can(user, mod, action) or (action == "read" and can(user, "executive", "read")):
            return rec
        raise UnauthorizedMetric(
            f"Permission denied: {mod}:{action}",
            metric_id=rec["id"],
            extra={"module": mod, "action": action},
        )

    def parse(self, metric_id: str, params: dict | None, user: dict, perspective: str | None) -> tuple[dict, dict, MetricQuery]:
        rec = self.authorize(user, metric_id)
        query = parse_metric_query(rec["id"], params)
        rbac = effective_scope(user, perspective)
        query = enforce_scope(rbac, query)
        query.role = rbac.get("role")
        return rec, rbac, query

    def _mongo_scope(self, rbac: dict) -> dict:
        q: dict[str, Any] = {}
        role = rbac.get("role")
        if role == "DIG" and rbac.get("division"):
            q["division"] = rbac["division"]
        elif role in ("JDR", "SRO") and rbac.get("district"):
            q["district"] = rbac["district"]
        return q

    async def _districts(self, rbac: dict, query: MetricQuery) -> list:
        rows = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        role = rbac.get("role")
        if role and role != "IGR-HQ":
            wanted_dist = query.district
            if query.geo_level == "district":
                wanted_dist = query.geo_key or wanted_dist
            if wanted_dist and not any(d.get("name") == wanted_dist for d in rows):
                raise UnauthorizedScope(
                    "District is outside your jurisdiction",
                    metric_id=query.metric_id,
                    extra={"requested": wanted_dist},
                )
            wanted_div = query.division
            if query.geo_level == "division":
                wanted_div = query.geo_key or wanted_div
            if wanted_div and not any(d.get("division") == wanted_div for d in rows):
                raise UnauthorizedScope(
                    "Division is outside your jurisdiction",
                    metric_id=query.metric_id,
                    extra={"requested": wanted_div},
                )
        level, key = query.geo_tuple()
        if level == "division":
            rows = [d for d in rows if d.get("division") == key]
        elif level == "district":
            rows = [d for d in rows if d.get("name") == key]
        elif level == "sro":
            sro = await self.db.sros.find_one({"code": key}, {"_id": 0}) or {}
            dist = sro.get("district")
            rows = [d for d in rows if d.get("name") == dist] if dist else rows
        urban = query.urban_rural
        if urban == "urban":
            rows = [d for d in rows if d.get("tier1")]
        elif urban == "rural":
            rows = [d for d in rows if not d.get("tier1")]
        return rows

    async def _snapshot_value(self, rbac: dict, metric_id: str, districts: list, query: MetricQuery | None = None):
        snap = await compute_kpi_snapshot(rbac)
        all_d = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        statewide_rev = sum(d.get("revenue_cr") or 0 for d in all_d) or 1
        scoped_rev = sum(d.get("revenue_cr") or 0 for d in districts)
        share = (scoped_rev / statewide_rev) if districts else 1.0
        if metric_id.startswith(("REV", "REG")):
            snap = scale_snap(snap, share, districts)
            facts = await self._facts_overlay(rbac, query)
            snap.update(facts)
        elif metric_id.startswith(("SRV", "PEN", "CAP")):
            sros = await self._scoped_sros(rbac, query)
            statewide_pend = sum(d.get("pendency") or 0 for d in all_d) or 1
            scoped_pend = sum(d.get("pendency") or 0 for d in districts)
            pend_share = (scoped_pend / statewide_pend) if districts else 1.0
            snap = scale_ops_snap(snap, pend_share=pend_share, scoped_districts=districts, scoped_sros=sros)
            snap.update(await self._ops_facts_overlay(rbac, query))
            snap.update(await self._refund_counts(rbac, query, metric_id))
        elif metric_id.startswith(("RSK", "NW")):
            cases, nets = await self._rsk_scope(rbac, query)
            if metric_id.startswith("RSK"):
                snap = overlay_from_cases(snap, cases, districts)
                snap.update(await self._rsk_facts_overlay(rbac, query))
            else:
                snap = overlay_from_networks(snap, nets)
        elif metric_id.startswith("CIT"):
            journey = await self.db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
            snap = overlay_from_citizen(snap, journey, districts)
        elif metric_id.startswith("PAY"):
            snap.update(await self._pay_facts_overlay(rbac, query))
        elif metric_id.startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
            snap = overlay_from_zones(snap, zones)
        elif metric_id.startswith(("SYS", "DQA")):
            connectors, incidents = [], []
            try:
                connectors = await self.db.connector_status.find({}, {"_id": 0}).to_list(50)
            except Exception:
                connectors = []
            try:
                incidents = await self.db.incidents.find({}, {"_id": 0}).to_list(50)
            except Exception:
                incidents = []
            snap = overlay_from_ops(snap, connectors, incidents)
            if metric_id.startswith("DQA"):
                snap.update(await self._dqa_facts_overlay(rbac, query))
        if metric_id in snap:
            return snap[metric_id], snap
        rev = scoped_rev
        if metric_id == "PEAK-01":
            return 1.35, snap
        if metric_id == "SRO-REV":
            return round(rev * 0.08, 2), snap
        if metric_id == "SRO-GROWTH":
            return 6.2, snap
        if metric_id == "SRO-LOW":
            worst = min((_pct(d.get("revenue_cr") or 0, d.get("target_cr") or 1) for d in districts), default=0)
            return worst, snap
        return None, snap

    async def _sro_aliases(self, token: str | None) -> list[str]:
        if not token:
            return []
        offices = await self.db.sros.find({}, {"_id": 0, "code": 1, "name": 1}).to_list(500)
        return sro_tokens(offices, token)

    async def _facts_docs(self, rbac: dict, query: MetricQuery | None) -> list:
        fy = query.fy if query else None
        extras = (query.extras if query else {}) or {}
        aliases = await self._sro_aliases(query.sro if query else None)
        match = query_match(
            rbac,
            fy=fy,
            month=extras.get("month"),
            division=query.division if query else None,
            district=query.district if query else None,
            sro_aliases=aliases,
            urban_rural=query.urban_rural if query else None,
            document_type=query.article if query else None,
            property_type=extras.get("propertyType"),
            land_type=extras.get("landType"),
            gender=extras.get("gender"),
            age_group=extras.get("ageGroup"),
            service_type=extras.get("serviceType"),
            officer=extras.get("officer"),
            slot=extras.get("slot"),
            age_bucket=extras.get("ageBucket"),
        )
        return await self.db.registration_facts.find(match, {"_id": 0}).to_list(12000)

    async def _facts_overlay(self, rbac: dict, query: MetricQuery | None) -> dict:
        """REG-11..18 from registration_facts using MIS `_aggregate` formulas. Empty if no mart."""
        try:
            docs = await self._facts_docs(rbac, query)
            if not docs:
                return {}
            pack = _aggregate(docs, [], [], query.fy if query else None)
            values = pack[0] if isinstance(pack, tuple) else (pack.get("values") or {})
            return facts_kpis_from_aggregate(values)
        except Exception:
            return {}

    async def _scoped_sros(self, rbac: dict, query: MetricQuery | None) -> list:
        rows = filter_sros(await self.db.sros.find({}, {"_id": 0}).to_list(500), rbac)
        if not query:
            return rows
        level, key = query.geo_tuple()
        if query.sro or level == "sro":
            token = query.sro or key
            aliases = set(sro_tokens(rows, token))
            return [s for s in rows if (s.get("code") in aliases or s.get("name") in aliases)]
        if query.district or level == "district":
            name = query.district or key
            return [s for s in rows if s.get("district") == name]
        if query.division or level == "division":
            div = query.division or key
            return [s for s in rows if s.get("division") == div]
        return rows

    async def _slots(self, rbac: dict, query: MetricQuery | None) -> list:
        match = dict(self._mongo_scope(rbac))
        if query and query.district:
            match["district"] = query.district
        if query and query.sro:
            aliases = await self._sro_aliases(query.sro)
            match.update(sro_mongo_or(aliases) or {"sro": query.sro})
        extras = (query.extras if query else {}) or {}
        if extras.get("slot"):
            match["slot"] = extras["slot"]
        try:
            return await self.db.appointment_slots.find(match, {"_id": 0}).to_list(4000)
        except Exception:
            return []

    async def _ops_facts_overlay(self, rbac: dict, query: MetricQuery | None) -> dict:
        try:
            docs = await self._facts_docs(rbac, query)
            if not docs:
                return {}
            slots = await self._slots(rbac, query)
            sros = await self._scoped_sros(rbac, query)
            pack = _aggregate(docs, slots, sros, query.fy if query else None)
            values = pack[0] if isinstance(pack, tuple) else (pack.get("values") or {})
            return facts_ops_from_aggregate(values)
        except Exception:
            return {}

    async def _rsk_scope(self, rbac: dict, query: MetricQuery | None) -> tuple[list, list]:
        q = dict(self._mongo_scope(rbac))
        extras = (query.extras if query else {}) or {}
        if query and query.district:
            q["district"] = query.district
        elif query and query.geo_level == "district" and query.geo_key:
            q["district"] = query.geo_key
        if query and query.division:
            q["division"] = query.division
        if query and query.sro:
            aliases = await self._sro_aliases(query.sro)
            q["sro"] = {"$in": aliases} if aliases else query.sro
        cases, nets = [], []
        try:
            cases = await self.db.risk_cases.find(q, {"_id": 0}).to_list(500)
        except Exception:
            cases = []
        try:
            nets = await self.db.fraud_networks.find(q, {"_id": 0}).to_list(100)
        except Exception:
            nets = []
        cases = filter_risk_cases(
            cases, extras,
            sro=query.sro if query else None,
            sro_aliases=await self._sro_aliases(query.sro) if query else None,
            article=query.article if query else None,
        )
        nets = filter_networks(nets, extras)
        return cases, nets

    async def _rsk_facts_overlay(self, rbac: dict, query: MetricQuery | None) -> dict:
        try:
            docs = await self._facts_docs(rbac, query)
            if not docs:
                return {}
            slots = await self._slots(rbac, query)
            sros = await self._scoped_sros(rbac, query)
            pack = _aggregate(docs, slots, sros, query.fy if query else None)
            values = pack[0] if isinstance(pack, tuple) else (pack.get("values") or {})
            return facts_rsk_from_aggregate(values)
        except Exception:
            return {}

    async def _pay_facts_overlay(self, rbac: dict, query: MetricQuery | None) -> dict:
        out = {}
        try:
            docs = await self._facts_docs(rbac, query)
            if docs:
                n = pay_count_from_facts(docs)
                if n is not None:
                    out["PAY-01"] = n
                slots = await self._slots(rbac, query)
                sros = await self._scoped_sros(rbac, query)
                pack = _aggregate(docs, slots, sros, query.fy if query else None)
                values = pack[0] if isinstance(pack, tuple) else (pack.get("values") or {})
                out.update(facts_pay_from_aggregate(values))
        except Exception:
            return out
        return out

    async def _dqa_facts_overlay(self, rbac: dict, query: MetricQuery | None) -> dict:
        try:
            docs = await self._facts_docs(rbac, query)
            if not docs:
                return {}
            slots = await self._slots(rbac, query)
            sros = await self._scoped_sros(rbac, query)
            pack = _aggregate(docs, slots, sros, query.fy if query else None)
            values = pack[0] if isinstance(pack, tuple) else (pack.get("values") or {})
            return facts_dqa_from_aggregate(values)
        except Exception:
            return {}

    async def _asr_zones(self, rbac: dict, query: MetricQuery | None) -> list:
        q = {}
        if query and query.district:
            q["district"] = query.district
        elif rbac.get("role") in ("JDR", "SRO") and rbac.get("district"):
            q["district"] = rbac["district"]
        extras = (query.extras if query else {}) or {}
        if extras.get("zone"):
            q["zone_code"] = extras["zone"]
        rows = await self.db.asr_zones.find(q, {"_id": 0}).to_list(200)
        if rbac.get("role") == "DIG" and rbac.get("division"):
            rows = [z for z in rows if z.get("division") == rbac["division"] or not z.get("division")]
        return rows

    async def _refund_counts(self, rbac: dict, query: MetricQuery | None, metric_id: str) -> dict:
        if not metric_id.startswith("PEN"):
            return {}
        q = dict(self._mongo_scope(rbac))
        if query and query.district:
            q["district"] = query.district
        try:
            cases = await self.db.refund_cases.find(q, {"_id": 0}).to_list(800)
        except Exception:
            return {}
        if not cases:
            return {}
        pending = [c for c in cases if c.get("status") == "Pending"]
        return {
            "PEN-07": float(len(pending)),
            "PEN-08": float(len([c for c in pending if (c.get("age_days") or 0) >= 90])),
        }

    def _status(self, rec: dict, value, target=None) -> str:
        return metric_status(
            value=value,
            unit=rec.get("unit"),
            direction=rec.get("directionality"),
            target=target,
            certified=rec.get("certified"),
            experimental=rec.get("experimental") or rec.get("is_experimental"),
        )

    def _geo_value(self, d: dict, metric_id: str, sros: list | None = None, cases: list | None = None, nets: list | None = None, zones: list | None = None):
        if metric_id.startswith(("SRV", "PEN", "CAP")):
            return ops_geo_value(d, metric_id, sros)
        if metric_id.startswith(("RSK", "NW")):
            return rsk_geo_value(d, metric_id, cases, nets)
        if metric_id.startswith(("ZONE", "PEER", "AREA", "CIT")):
            return asr_geo_value(d, metric_id, zones)
        key = _metric_rank_key(metric_id)
        if key == "achievement":
            return _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0)
        return d.get(key) if d.get(key) is not None else d.get("revenue_cr")

    def build_summary(
        self,
        rec: dict,
        *,
        current,
        snap: dict,
        districts: list,
        query: MetricQuery,
        rbac: dict,
    ) -> dict:
        canonical = rec["id"]
        scale = ARTICLE_SHARE.get(query.article, 1.0) if query.article else 1.0
        value = current
        if value is not None and scale != 1.0 and rec.get("unit") in ("₹ Cr", "count"):
            value = round(float(value) * scale, 2)
        tgt = None
        if canonical in ("REV-06", "REV-08", "REV-09", "REV-10"):
            tgt = round(sum(d.get("target_cr") or 0 for d in districts), 2)
        prior = snap.get("REV-07") if canonical.startswith("REV") else None
        achievement = None
        variance = None
        try:
            if tgt and canonical == "REV-06" and value is not None:
                achievement = _pct(value, tgt)
                variance = round(float(value) - tgt, 2)
            elif canonical == "REV-08" and value is not None:
                achievement = value
                variance = round(100 - float(value), 1)
        except (TypeError, ValueError) as exc:
            raise CalculationFailure(str(exc), metric_id=canonical) from exc
        yoy = snap.get("REV-11") if canonical.startswith("REV") else None
        run = _run_rate(
            sum(d.get("revenue_cr") or 0 for d in districts),
            sum(d.get("target_cr") or 0 for d in districts),
            12,
        ) if districts else {}
        status_target = tgt if rec.get("unit") in ("₹ Cr", "₹ L", "₹", "count") else None
        payload = stamp_kpis({
            "value": value,
            "current_value": value,
            "target": tgt,
            "variance": variance,
            "achievement": achievement,
            "prior_period": prior,
            "yoy": yoy,
            "forecast": run.get("projected_fy_cr") if canonical.startswith("REV") else None,
            "confidence": 0.78 if rec.get("certified") else 0.55,
            "status": self._status(rec, value, target=status_target),
            "formatted": format_value(value, rec.get("unit")),
            "unavailable": value is None,
        }, {"value": canonical})
        level, key = query.geo_tuple()
        return _as_contract(MetricSummaryResponse, {
            "metric": rec,
            "summary": payload,
            "scope": {
                "geoLevel": level, "geoKey": key, "fy": query.fy,
                "article": query.article, "urbanRural": query.urban_rural,
                "role": rbac.get("role"), "division": query.division, "district": query.district,
                "sro": query.sro,
            },
            "period": query.fy,
            "freshness": rec.get("freshness") or rec.get("refresh_frequency"),
            "as_of": CERTIFIED_AS_OF,
            "certification_status": rec.get("certification_status"),
            "confidence": payload.get("confidence"),
            "run_rate": run,
            "stale": False,
            "degraded": not districts,
            "degrade_reason": None if districts else "No districts in scope",
            "clamped": query.clamped,
        })

    def build_series(self, rec: dict, trend: list, fy: str, snap: dict | None = None) -> dict:
        canonical = rec["id"]
        rank = _metric_rank_key(canonical)
        series = []
        for p in trend:
            point = {"period": p["period"], "value": p.get("revenue"), "target": p.get("target")}
            if rank == "achievement" and p.get("target"):
                point["value"] = _pct(p.get("revenue") or 0, p.get("target") or 0)
            series.append(point)
        if canonical.startswith(("REV", "REG")):
            series = enrich_series(series, snap, fy)
        series = [p for p in series if p.get("value") is not None]
        return _as_contract(MetricSeriesResponse, {
            "metric_id": canonical, "series": series, "fy": fy, "unit": rec.get("unit"),
            "layers": ["value", "target", "cumulative", "prior", "forecast"] if canonical.startswith(("REV", "REG")) else (
                ["value", "p50", "p90"] if canonical.startswith("SRV") else ["value"]
            ),
        })

    def build_breakdown(self, rec: dict, *, level: str, key: str, dimension: str | None, districts: list, sros: list, district: str | None, article: str | None = None, extras: dict | None = None) -> dict:
        canonical = rec["id"]
        dim = dimension or breakdown_dimension(canonical, level, extras)
        next_level = dim
        rows = []
        if dim == "article" or level == "sro":
            rev = sum(d.get("revenue_cr") or 0 for d in districts)
            rows = article_rows(rev, article)
            # Last-mile: instrument grain opens transactions_sample ledger (no new KPI ID).
            next_level = "transaction" if article else "article"
            dim = "article"
        elif dim == "urbanRural":
            ur = _urban_rural(districts)
            rows = [
                {"name": "Urban", "value": ur.get("urban_revenue_cr") if canonical.startswith("REV") else ur.get("urban_regs")},
                {"name": "Rural", "value": ur.get("rural_revenue_cr") if canonical.startswith("REV") else ur.get("rural_regs")},
            ]
            next_level = "district"
        elif dim == "division" or level == "state":
            if canonical.startswith(("SRV", "PEN", "CAP")):
                rows = division_ops_rows(districts, canonical, sros)
                next_level = "division"
            else:
                rows = _division_rollup(districts)
                for r in rows:
                    r["name"] = r.get("division")
                    r["value"] = self._geo_value(
                        {"revenue_cr": r.get("revenue_cr"), "target_cr": r.get("target_cr"),
                         "registrations": r.get("registrations"), "pendency": r.get("pendency"),
                         "risk_index": r.get("risk_index") or r.get("risk"), "sla_compliance": r.get("sla_compliance"),
                         "online_share": r.get("online_share")},
                        canonical,
                    )
                next_level = "division"
        elif dim == "sro" or level == "district":
            dist_name = key if level == "district" else district
            rows = [_sro_breakdown_row(s) for s in sros if not dist_name or s.get("district") == dist_name]
            fam = canonical[:3]
            for r, s in zip(rows, [s for s in sros if not dist_name or s.get("district") == dist_name]):
                if fam in ("SRV", "PEN", "CAP"):
                    r["value"] = sro_metric_value(s, canonical)
                else:
                    r["value"] = r.get("utilisation")
            if canonical.startswith(("REV", "REG")):
                next_level = "article"
            elif fam == "SRV":
                next_level = "serviceType"
            elif fam == "PEN":
                next_level = "ageBucket"
            elif fam == "CAP":
                next_level = "slot"
            else:
                next_level = "sro"
        else:
            rows = [_district_breakdown_row(d) for d in districts]
            for r in rows:
                r["value"] = self._geo_value(r, canonical, sros)
            next_level = "district"
        rows = sorted(rows, key=lambda r: -(r.get("value") or 0))
        return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": dim, "next_level": next_level, "rows": rows})

    def build_compare(self, rec: dict, value, snap: dict, fy: str, compare_to: str | None, target=None, forecast=None, state_value=None, peer=None) -> dict:
        canonical = rec["id"]
        pack = compare_pack(
            current=value, snap=snap, fy=fy, compare_to=compare_to,
            target=target, forecast=forecast, state_value=state_value, peer=peer,
            family=canonical[:3],
        )
        if canonical.startswith("REV") and value is not None and pack.get("prior_period", {}).get("value") is not None:
            try:
                pack["delta"] = round(float(value) - float(pack["prior_period"]["value"]), 2)
            except (TypeError, ValueError) as exc:
                raise CalculationFailure(str(exc), metric_id=canonical) from exc
        return _as_contract(MetricCompareResponse, {"metric_id": canonical, **pack})

    def build_geo(self, rec: dict, districts: list, sros: list | None = None, cases: list | None = None, nets: list | None = None, zones: list | None = None) -> dict:
        canonical = rec["id"]
        points = []
        for d in districts:
            v = self._geo_value(d, canonical, sros, cases, nets, zones)
            points.append({
                "name": d.get("name"),
                "division": d.get("division"),
                "lat": d.get("lat"),
                "lng": d.get("lng"),
                "value": v,
                "revenue_cr": d.get("revenue_cr"),
                "achievement": _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
                "registrations": d.get("registrations"),
                "pendency": d.get("pendency"),
                "risk_index": d.get("risk_index"),
            })
        return _as_contract(MetricGeoResponse, {
            "metric_id": canonical,
            "valueKey": "value",
            "unit": rec.get("unit"),
            "scale": (
                "risk" if canonical.startswith(("RSK", "NW"))
                else "achievement" if rec.get("unit") == "%" or _metric_rank_key(canonical) == "achievement"
                else "magnitude"
            ),
            "points": points,
        })

    async def list_metrics(self, user: dict, domain: str | None = None, module: str | None = None, q: str | None = None) -> dict:
        if not (can(user, "executive", "read")):
            raise UnauthorizedMetric("Permission denied: executive:read")
        rows = []
        needle = (q or "").lower()
        for mid in known_ids():
            rec = self.definition(mid)
            if domain and rec.get("domain") != domain:
                continue
            if module and rec.get("module") != module:
                continue
            hay = f"{rec.get('id')} {rec.get('label')} {rec.get('formula')}".lower()
            if needle and needle not in hay:
                continue
            if not (can(user, rec["module"], "read") or can(user, "executive", "read")):
                continue
            rows.append({
                "id": rec["id"],
                "label": rec["label"],
                "unit": rec["unit"],
                "domain": rec["domain"],
                "family": rec.get("family"),
                "module": rec["module"],
                "certified": rec.get("certified"),
                "experimental": rec.get("experimental"),
                "page_modules": rec["page_modules"],
            })
        await log_event(actor=user, action="view", resource="metrics_catalog", meta={"count": len(rows)})
        return {"metrics": rows, "count": len(rows), "as_of": CERTIFIED_AS_OF}

    async def get_metric(self, user: dict, metric_id: str) -> dict:
        rec = self.authorize(user, metric_id)
        canonical = rec["id"]
        if rec.get("deprecated_alias"):
            await log_event(
                actor=user, action="view_deprecated_alias", resource="metric",
                resource_id=canonical, meta={"legacy_id": metric_id},
            )
        else:
            await log_event(actor=user, action="view", resource="metric", resource_id=canonical)
        return rec

    async def summary(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        ck = cache_key(rec["id"], {"role": rbac.get("role"), "division": rbac.get("division"),
                                   "district": rbac.get("district"), "fy": query.fy,
                                   "sro": query.sro, "article": query.article})
        hit = cache_get(ck)
        if isinstance(hit, dict) and hit.get("metric_id"):
            hit["cached"] = True
            return hit
        districts = await self._districts(rbac, query)
        value, snap = await self._snapshot_value(rbac, rec["id"], districts, query)
        out = self.build_summary(rec, current=value, snap=snap, districts=districts, query=query, rbac=rbac)
        cache_set(ck, out)
        level, key = query.geo_tuple()
        await log_event(actor=user, action="view", resource="metric_summary", resource_id=rec["id"],
                        meta={"level": level, "key": key, "fy": query.fy})
        return out

    async def series(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = await self._districts(rbac, query)
        all_d = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        statewide = sum(d.get("revenue_cr") or 0 for d in all_d) or 1
        share = (sum(d.get("revenue_cr") or 0 for d in districts) / statewide) if districts else 1.0
        doc = await self.db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
        raw = [{"period": s["period"], "revenue": s.get("actual"), "target": s.get("target")}
               for s in (doc or {}).get("series", []) if s.get("type") == "actual"]
        trend = _scale_trend(_filter_trend_fy(raw, query.fy), share)
        _, snap = await self._snapshot_value(rbac, rec["id"], districts, query)
        if rec["id"].startswith(("SRV", "PEN", "CAP")):
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            ops_series = monthly_ops_series(docs, rec["id"])
            if ops_series:
                return _as_contract(MetricSeriesResponse, {
                    "metric_id": rec["id"], "series": ops_series, "fy": query.fy, "unit": rec.get("unit"),
                    "layers": ["value", "p50", "p90"] if rec["id"].startswith("SRV") else ["value", "inflow", "outflow", "cumulative"],
                    "note": "Observed from registration_facts month grain — not the Command Centre revenue series.",
                })
            point = [{"period": query.fy, "value": snap.get(rec["id"]), "attribution": "descriptive"}]
            return _as_contract(MetricSeriesResponse, {
                "metric_id": rec["id"], "series": point, "fy": query.fy, "unit": rec.get("unit"),
                "layers": ["value"],
                "note": "No monthly grain in office marts; snapshot shown as a single observed point.",
            })
        if rec["id"].startswith(("RSK", "NW")):
            cases, _nets = await self._rsk_scope(rbac, query)
            rsk_series = monthly_rsk_series(cases, rec["id"])
            if rsk_series:
                return _as_contract(MetricSeriesResponse, {
                    "metric_id": rec["id"], "series": rsk_series, "fy": query.fy, "unit": rec.get("unit"),
                    "layers": ["value"],
                    "note": "Observed from risk_cases.created month grain — not the Command Centre revenue series.",
                })
            point = [{"period": query.fy, "value": snap.get(rec["id"]), "attribution": "descriptive"}]
            return _as_contract(MetricSeriesResponse, {
                "metric_id": rec["id"], "series": point, "fy": query.fy, "unit": rec.get("unit"),
                "layers": ["value"],
                "note": "No monthly grain in the case mart; snapshot shown as a single observed point.",
            })
        if rec["id"].startswith("CIT"):
            journey = await self.db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
            series = csat_series(journey)
            if series:
                return _as_contract(MetricSeriesResponse, {
                    "metric_id": rec["id"], "series": series, "fy": query.fy, "unit": rec.get("unit"),
                    "layers": ["value"],
                    "note": "Observed from citizen_journey csat_trend — not the Command Centre revenue series.",
                })
        return self.build_series(rec, trend, query.fy, snap)

    async def breakdown(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = await self._districts(rbac, query)
        level, key = query.geo_tuple()
        dim = query.dimension or breakdown_dimension(rec["id"], level, query.extras)
        sros = await self._scoped_sros(rbac, query) if rec["id"].startswith(("SRV", "PEN", "CAP")) or dim == "sro" or level in ("district", "sro") else []
        if rec["id"].startswith(("SRV", "PEN", "CAP")):
            return await self._ops_breakdown(rec, rbac, query, districts, sros)
        if rec["id"].startswith(("RSK", "NW")):
            return await self._rsk_breakdown(rec, rbac, query, districts)
        if rec["id"].startswith(("CIT", "PAY")) or rec["id"].startswith(("ZONE", "PEER", "AREA")):
            return await self._cx_breakdown(rec, rbac, query, districts)
        if rec["id"].startswith(("SYS", "DQA")):
            return await self._plat_breakdown(rec, rbac, query, districts)
        if dim == "sro" or level in ("district", "sro"):
            sros = filter_sros(await self.db.sros.find({}, {"_id": 0}).to_list(500), rbac)
        return self.build_breakdown(
            rec, level=level, key=key, dimension=dim,
            districts=districts, sros=sros, district=query.district, article=query.article,
            extras=query.extras,
        )

    async def _ops_breakdown(self, rec: dict, rbac: dict, query: MetricQuery, districts: list, sros: list) -> dict:
        canonical = rec["id"]
        level, key = query.geo_tuple()
        extras = query.extras or {}
        dim = query.dimension or breakdown_dimension(canonical, level, extras)
        if dim in ("serviceType", "slot", "ageBucket", "case", "officer"):
            docs, slots, refunds, work = [], [], [], []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            try:
                slots = await self._slots(rbac, query)
            except Exception:
                slots = []
            q = dict(self._mongo_scope(rbac))
            if query.district:
                q["district"] = query.district
            try:
                refunds = await self.db.refund_cases.find(q, {"_id": 0}).to_list(200)
            except Exception:
                refunds = []
            try:
                work = await self.db.cases.find(q, {"_id": 0}).to_list(80)
            except Exception:
                work = []
            if dim == "serviceType":
                rows = group_counts(docs, "service_type")
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": dim, "next_level": "serviceType", "rows": rows})
            if dim == "slot":
                if slots:
                    used = {}
                    for s in slots:
                        used[s.get("slot") or "—"] = used.get(s.get("slot") or "—", 0) + (s.get("used") or 0)
                    rows = [{"name": k, "value": v, "attribution": "descriptive"} for k, v in sorted(used.items(), key=lambda x: -x[1])]
                else:
                    rows = group_counts(docs, "slot")
                # Last-mile: slot → appointment/case evidence
                next_slot = "case" if extras.get("slot") else "slot"
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": dim, "next_level": next_slot, "rows": rows})
            if dim == "officer":
                rows = group_counts(docs, "officer") if docs else []
                if not rows:
                    q_off = dict(self._mongo_scope(rbac))
                    if query.district:
                        q_off["district"] = query.district
                    try:
                        refunds_o = await self.db.refund_cases.find(q_off, {"_id": 0}).to_list(200)
                    except Exception:
                        refunds_o = []
                    counts = {}
                    for c in refunds_o:
                        k = c.get("officer") or "—"
                        counts[k] = counts.get(k, 0) + 1
                    rows = [{"name": k, "value": v, "attribution": "descriptive"} for k, v in sorted(counts.items(), key=lambda x: -x[1])]
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "officer", "next_level": "officer", "rows": rows})
            if dim == "ageBucket":
                _, snap = await self._snapshot_value(rbac, canonical, districts, query)
                ageing = ageing_from_facts(docs) or ageing_from_snap(snap)
                rows = [{"name": r["bucket"], "value": r["count"], "attribution": "descriptive"} for r in ageing]
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": dim, "next_level": "ageBucket", "rows": rows})
            pool = refunds if canonical.startswith(("PEN-07", "PEN-08")) else (list(refunds) + list(work))
            if not pool:
                pending = [d for d in docs if d.get("pending")]
                pool = pending
            extras_age = extras.get("ageBucket")
            extras_svc = extras.get("serviceType")
            extras_slot = extras.get("slot")
            extras_officer = extras.get("officer")
            if extras_age:
                pool = [c for c in pool if case_in_age_bucket(c, extras_age)]
            if extras_svc:
                pool = [c for c in pool if (c.get("service_type") or "") == extras_svc]
            if extras_slot:
                pool = [c for c in pool if (c.get("slot") or "") == extras_slot]
            if extras_officer:
                pool = [c for c in pool if (c.get("officer") or c.get("assignee") or c.get("owner") or "") == extras_officer]
            queue = breach_queue(pool, metric_id=canonical)
            rows = [{
                "name": r.get("id") or r.get("title"),
                "value": r.get("age_days"),
                "stage": r.get("stage"),
                "owner": r.get("owner"),
                "district": r.get("district"),
                "attribution": "descriptive",
            } for r in queue]
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "case", "next_level": "case", "rows": rows})
        return self.build_breakdown(
            rec, level=level, key=key, dimension=dim,
            districts=districts, sros=sros, district=query.district, article=query.article,
            extras=extras,
        )

    async def _rsk_breakdown(self, rec: dict, rbac: dict, query: MetricQuery, districts: list) -> dict:
        canonical = rec["id"]
        level, key = query.geo_tuple()
        extras = query.extras or {}
        dim = query.dimension or breakdown_dimension(canonical, level, extras)
        cases, nets = await self._rsk_scope(rbac, query)
        if dim == "division":
            rows = division_rsk_rows(districts, canonical, cases, nets)
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "division", "next_level": "division", "rows": rows})
        if dim == "district":
            rows = []
            for d in districts:
                rows.append({
                    "name": d.get("name"), "division": d.get("division"),
                    "value": rsk_geo_value(d, canonical, cases, nets),
                    "risk_index": d.get("risk_index"),
                    "attribution": "descriptive",
                })
            next_level = "district"
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "district",
                "next_level": next_level, "rows": sorted(rows, key=lambda r: -(r.get("value") or 0)),
            })
        if dim == "sro":
            counts: dict[str, list] = {}
            for c in cases:
                counts.setdefault(c.get("sro") or "—", []).append(c)
            rows = [{"name": k, "code": k, "value": len(v), "attribution": "descriptive"} for k, v in counts.items()]
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "sro", "next_level": "sro",
                "rows": sorted(rows, key=lambda r: -r["value"]),
            })
        if dim == "riskBand":
            bands = {"High": 0, "Medium": 0, "Low": 0}
            for c in cases:
                score = c.get("risk_score") or 0
                bands["High" if score >= 80 else ("Medium" if score >= 50 else "Low")] += 1
            rows = [{"name": k, "value": v, "attribution": "descriptive"} for k, v in bands.items()]
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "riskBand", "next_level": "riskBand", "rows": rows})
        if dim == "network":
            rows = [{
                "name": n.get("network_id") or n.get("id"),
                "title": n.get("name"),
                "district": n.get("district"),
                "value": n.get("risk_score"),
                "severity": n.get("severity"),
                "attribution": "descriptive",
            } for n in nets]
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "network", "next_level": "network",
                "rows": sorted(rows, key=lambda r: -(r.get("value") or 0)),
            })
        if dim == "entity":
            net = nets[0] if nets else {}
            if extras.get("network"):
                net = next((n for n in nets if (n.get("network_id") or n.get("id")) == extras.get("network")), net)
            rows = entity_rows(net, extras)
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "entity", "next_level": "entity", "rows": rows})
        if dim == "relationship":
            net = nets[0] if nets else {}
            if extras.get("network"):
                net = next((n for n in nets if (n.get("network_id") or n.get("id")) == extras.get("network")), net)
            rows = relationship_rows(net, extras.get("entity"))
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "relationship", "next_level": "transaction", "rows": rows})
        if dim == "transaction":
            net = nets[0] if nets else {}
            if extras.get("network"):
                net = next((n for n in nets if (n.get("network_id") or n.get("id")) == extras.get("network")), net)
            nid = net.get("network_id") or net.get("id")
            txn_q = {"network_id": nid} if nid else {}
            txns = await self.db.network_transactions.find(txn_q, {"_id": 0}).to_list(500)
            rows = transaction_rows(net, extras.get("entity"), txns or None)
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "transaction", "next_level": "evidence", "rows": rows})
        queue = review_queue(cases, metric_id=canonical)
        rows = [{
            "name": r.get("id"), "value": r.get("score"), "district": r.get("district"),
            "stage": r.get("status"), "reason": r.get("reason"), "attribution": "descriptive",
        } for r in queue]
        return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "case", "next_level": "case", "rows": rows})

    async def _plat_breakdown(self, rec: dict, rbac: dict, query: MetricQuery, districts: list) -> dict:
        """SYS / DQA last-mile — qualityDimension from missing_fields; SYS stays system grain."""
        canonical = rec["id"]
        level, _key = query.geo_tuple()
        extras = query.extras or {}
        dim = query.dimension or breakdown_dimension(canonical, level, extras)
        if canonical.startswith("DQA"):
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            pack = None
            try:
                slots = await self._slots(rbac, query)
                sros = await self._scoped_sros(rbac, query)
                pack = _aggregate(docs, slots, sros, query.fy if query else None)
            except Exception:
                pack = None
            breakdowns = pack[2] if isinstance(pack, tuple) and len(pack) > 2 else {}
            if dim == "qualityDimension" or extras.get("qualityDimension") or level == "district":
                rows = field_completeness(breakdowns)
                if not rows:
                    # Fallback: governed static quality fields with observed missing counts
                    counts = {}
                    for d in docs:
                        mf = d.get("missing_fields")
                        if isinstance(mf, list):
                            for f in mf:
                                counts[f] = counts.get(f, 0) + 1
                        elif isinstance(mf, str) and mf:
                            counts[mf] = counts.get(mf, 0) + 1
                    rows = [{"name": k, "value": v, "attribution": "descriptive"} for k, v in sorted(counts.items(), key=lambda x: -x[1])]
                else:
                    rows = [{"name": r.get("driver"), "value": r.get("impact"), "attribution": "descriptive"} for r in rows]
                qdim = extras.get("qualityDimension")
                if qdim:
                    rows = [r for r in rows if r.get("name") == qdim] or rows
                return _as_contract(MetricBreakdownResponse, {
                    "metric_id": canonical, "dimension": "qualityDimension",
                    "next_level": "qualityDimension", "rows": rows,
                })
            rows = [{"name": d.get("name"), "division": d.get("division"), "value": d.get("registrations") or 0, "attribution": "descriptive"} for d in districts]
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "district", "next_level": "district",
                "rows": sorted(rows, key=lambda r: -(r.get("value") or 0)),
            })
        # SYS — connector / system only
        connectors = []
        try:
            connectors = await self.db.connector_status.find({}, {"_id": 0}).to_list(50)
        except Exception:
            connectors = []
        rows = [{"name": c.get("name") or c.get("id"), "id": c.get("id"), "value": 1 if (c.get("status") or "") in ("live", "certified-sandbox") else 0, "status": c.get("status"), "attribution": "descriptive"} for c in connectors]
        return _as_contract(MetricBreakdownResponse, {
            "metric_id": canonical, "dimension": "system", "next_level": "system", "rows": rows,
        })

    async def _cx_breakdown(self, rec: dict, rbac: dict, query: MetricQuery, districts: list) -> dict:
        canonical = rec["id"]
        level, _key = query.geo_tuple()
        extras = query.extras or {}
        dim = query.dimension or breakdown_dimension(canonical, level, extras)
        if canonical.startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
            if extras.get("zone") or dim in ("micro_market", "property", "comparable"):
                zone = next((z for z in zones if z.get("zone_code") == extras.get("zone")), zones[0] if zones else {})
                rows = comparable_rows(zone)
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "comparable", "next_level": "comparable", "rows": rows})
            if level == "district" or dim == "zone" or query.district:
                rows = zone_rows(zones)
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "zone", "next_level": "comparable", "rows": rows})
            rows = []
            for d in districts:
                rows.append({
                    "name": d.get("name"), "division": d.get("division"),
                    "value": asr_geo_value(d, canonical, zones),
                    "attribution": "descriptive",
                })
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "district", "next_level": "district",
                "rows": sorted(rows, key=lambda r: -abs(r.get("value") or 0)),
            })
        if canonical.startswith("CIT"):
            journey = await self.db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
            if extras.get("journeyStage") or dim == "journeyStage":
                stage = extras.get("journeyStage")
                funnel = [r for r in journey_funnel(journey) if not stage or r.get("stage") == stage]
                rows = [{"name": r.get("stage"), "value": r.get("count"), "attribution": "descriptive"} for r in funnel]
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "journeyStage", "next_level": "case", "rows": rows})
            if dim == "journey" or level == "district":
                rows = [{"name": r.get("stage"), "value": r.get("count"), "attribution": "descriptive"} for r in journey_funnel(journey)]
                return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "journey", "next_level": "journeyStage", "rows": rows})
            rows = [{"name": d.get("name"), "division": d.get("division"), "value": d.get("grievances") or 0, "attribution": "descriptive"} for d in districts]
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "district", "next_level": "district",
                "rows": sorted(rows, key=lambda r: -(r.get("value") or 0)),
            })
        sros = await self._scoped_sros(rbac, query)
        if canonical.startswith("PAY") and dim == "defaceStatus":
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            rows = group_counts(docs, "deface_status")
            return _as_contract(MetricBreakdownResponse, {
                "metric_id": canonical, "dimension": "defaceStatus", "next_level": "defaceStatus", "rows": rows,
            })
        if dim == "sro" or level == "district":
            rows = [{"name": s.get("code") or s.get("name"), "code": s.get("code"), "district": s.get("district"), "value": s.get("revenue_cr"), "attribution": "descriptive"} for s in sros]
            return _as_contract(MetricBreakdownResponse, {"metric_id": canonical, "dimension": "sro", "next_level": "sro", "rows": rows})
        rows = [{"name": d.get("name"), "division": d.get("division"), "value": d.get("revenue_cr"), "attribution": "descriptive"} for d in districts]
        return _as_contract(MetricBreakdownResponse, {
            "metric_id": canonical, "dimension": "district", "next_level": "district",
            "rows": sorted(rows, key=lambda r: -(r.get("value") or 0)),
        })

    async def geo(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = await self._districts(rbac, query)
        sros = await self._scoped_sros(rbac, query) if rec["id"].startswith(("SRV", "PEN", "CAP")) else None
        cases, nets = (None, None)
        zones = None
        if rec["id"].startswith(("RSK", "NW")):
            cases, nets = await self._rsk_scope(rbac, query)
        if rec["id"].startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
        return self.build_geo(rec, districts, sros, cases, nets, zones)

    async def distribution(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        canonical = rec["id"]
        if canonical.startswith(("SRV", "PEN", "CAP")):
            sros = await self._scoped_sros(rbac, query)
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            if canonical.startswith("PEN"):
                _, snap = await self._snapshot_value(rbac, canonical, await self._districts(rbac, query), query)
                buckets = ageing_from_facts(docs) or ageing_from_snap(snap)
                return _as_contract(MetricDistributionResponse, {"metric_id": canonical, "kind": "age_buckets", "buckets": buckets})
            hist = wait_histogram(sros, docs)
            return _as_contract(MetricDistributionResponse, {"metric_id": canonical, "kind": "wait_histogram", "buckets": hist})
        if canonical.startswith(("RSK", "NW")):
            cases, nets = await self._rsk_scope(rbac, query)
            if canonical.startswith("RSK"):
                return _as_contract(MetricDistributionResponse, {
                    "metric_id": canonical, "kind": "histogram",
                    "buckets": score_histogram(cases),
                    "confidence": confidence_histogram(cases),
                })
            hist = [0] * 10
            for n in nets:
                score = n.get("risk_score") or 0
                hist[min(int(score // 10), 9)] += 1
            buckets = [{"bucket": f"{i * 10}-{i * 10 + 10}", "count": hist[i], "attribution": "descriptive"} for i in range(10)]
            return _as_contract(MetricDistributionResponse, {"metric_id": canonical, "kind": "histogram", "buckets": buckets})
        if canonical.startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
            return _as_contract(MetricDistributionResponse, {
                "metric_id": canonical, "kind": "histogram",
                "buckets": asr_price_histogram(zones),
                "confidence": asr_confidence_histogram(zones),
            })
        vals = [self._geo_value(d, canonical) or 0 for d in districts]
        if not vals:
            return _as_contract(MetricDistributionResponse, {"metric_id": canonical, "kind": "empty", "buckets": []})
        lo, hi = min(vals), max(vals)
        span = (hi - lo) or 1
        hist = [0] * 5
        for v in vals:
            hist[min(int((v - lo) / span * 5), 4)] += 1
        buckets = [{"bucket": f"Q{i + 1}", "count": hist[i]} for i in range(5)]
        return _as_contract(MetricDistributionResponse, {"metric_id": canonical, "kind": "quintile", "buckets": buckets, "min": lo, "max": hi})

    async def drivers(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        rev = sum(d.get("revenue_cr") or 0 for d in districts)
        canonical = rec["id"]
        if canonical.startswith(("RSK", "NW")):
            return await self._rsk_drivers(rec, rbac, query)
        if canonical.startswith(("CIT", "PAY")) or canonical.startswith(("ZONE", "PEER", "AREA")):
            return await self._cx_drivers(rec, rbac, query)
        if canonical.startswith(("SYS", "DQA")):
            return await self._plat_drivers(rec, rbac, query)
        if canonical.startswith("REV") or canonical.startswith("REG"):
            districts = await self._districts(rbac, query)
            rev = sum(d.get("revenue_cr") or 0 for d in districts)
            _, snap = await self._snapshot_value(rbac, rec["id"], districts, query)
            mix = article_rows(rev, query.article)
            drivers = [{"driver": r["name"], "impact": r["value"], "attribution": "descriptive"} for r in mix]
            ur = _urban_rural(districts)
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            property_mix = property_mix_from_docs(docs)
            return _as_contract(MetricDriversResponse, {
                "metric_id": canonical,
                "kind": "mix",
                "drivers": drivers,
                "related": rec.get("driver_metrics"),
                "attribution": "descriptive",
                "waterfall": waterfall_from_snap(snap),
                "heatmap": heatmap_district_article(districts),
                "decomposition": decompose_change(districts, snap),
                "funnel": mutation_funnel(snap),
                "urban_rural": [
                    {"driver": "Urban", "impact": ur.get("urban_revenue_cr") if canonical.startswith("REV") else ur.get("urban_regs"), "attribution": "descriptive"},
                    {"driver": "Rural", "impact": ur.get("rural_revenue_cr") if canonical.startswith("REV") else ur.get("rural_regs"), "attribution": "descriptive"},
                ],
                "property_mix": property_mix,
                "note": "Descriptive contribution from catalog splits and marts — not statistical causation.",
            })
        if canonical.startswith(("SRV", "PEN", "CAP")) or canonical.startswith("SRO"):
            return await self._ops_drivers(rec, rbac, query)
        ur = _urban_rural(districts)
        drivers = [
            {"driver": "Urban revenue", "impact": ur.get("urban_revenue_cr")},
            {"driver": "Rural revenue", "impact": ur.get("rural_revenue_cr")},
        ]
        return _as_contract(MetricDriversResponse, {"metric_id": canonical, "kind": "split", "drivers": drivers, "related": rec.get("driver_metrics")})

    async def _ops_drivers(self, rec: dict, rbac: dict, query: MetricQuery) -> dict:
        canonical = rec["id"]
        districts = await self._districts(rbac, query)
        sros = await self._scoped_sros(rbac, query)
        _, snap = await self._snapshot_value(rbac, canonical, districts, query)
        docs, slots, refunds = [], [], []
        try:
            docs = await self._facts_docs(rbac, query)
        except Exception:
            docs = []
        try:
            slots = await self._slots(rbac, query)
        except Exception:
            slots = []
        q = dict(self._mongo_scope(rbac))
        if query.district:
            q["district"] = query.district
        try:
            refunds = await self.db.refund_cases.find(q, {"_id": 0}).to_list(400)
        except Exception:
            refunds = []
        pack = None
        try:
            pack = _aggregate(docs, slots, sros, query.fy)
        except Exception:
            pack = None
        breakdowns = pack[2] if isinstance(pack, tuple) and len(pack) > 2 else {}
        officer_table = (breakdowns or {}).get("officer_table") or []
        ageing = ageing_from_facts(docs) or ageing_from_snap(snap)
        funnel = refund_stage_funnel(refunds) if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else service_funnel(snap, slots)
        heatmap = age_heatmap(districts, snap) if canonical.startswith("PEN") else (slot_heatmap(slots) or counter_heatmap(sros))
        pareto = rejection_pareto(docs) if docs else workload_rows(sros, officer_table)
        return _as_contract(MetricDriversResponse, {
            "metric_id": canonical,
            "kind": "operational",
            "drivers": pareto,
            "related": rec.get("driver_metrics"),
            "attribution": "descriptive",
            "waterfall": refund_amount_waterfall(refunds) if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else stage_duration_waterfall(snap),
            "waterfall_title": "Pending refund amount by stage (₹ Lakh)" if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else "Wait / completion components",
            "heatmap": heatmap,
            "heatmap_title": "District × age" if canonical.startswith("PEN") else "Weekday × slot (not clock-hour)",
            "heatmap_col": "ageBucket" if canonical.startswith("PEN") else "slot",
            "heatmaps": [
                {"title": "Weekday × slot", "rows": slot_heatmap(slots), "kind": "slot"},
                {"title": "Counter utilisation", "rows": counter_heatmap(sros), "kind": "counter"},
                {"title": "Age heatmap", "rows": age_heatmap(districts, snap), "kind": "age"},
            ],
            "funnel": funnel,
            "funnel_title": "Refund stages (refund_cases.stage)" if canonical.startswith("PEN-07") else "Service process",
            "funnel_stages": list(REFUND_STAGES) if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else None,
            "ageing": ageing,
            "boxplot": wait_boxplot(sros),
            "demand_capacity": demand_capacity(sros),
            "workload": workload_rows(sros, officer_table),
            "inflow_outflow": inflow_outflow(docs),
            "burn_down": burn_down(snap),
            "breach_queue": breach_queue(refunds or docs, metric_id=canonical),
            "concentration": concentration(districts),
            "histogram": wait_histogram(sros, docs),
            "clarification_loops": clarification_loop_rows(refunds) if canonical.startswith(("PEN-07", "PEN-08")) else [],
            "officer_concentration": officer_concentration(refunds) if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else [],
            "refund_status": refund_status_rows(refunds) if canonical.startswith(("PEN-07", "PEN-08", "PEN-09")) else [],
            "note": "Descriptive office intelligence from SRO mart, slots, and facts. Simulation vs observed is labelled separately. Human review required — not automatic legal action.",
        })

    async def _rsk_drivers(self, rec: dict, rbac: dict, query: MetricQuery) -> dict:
        canonical = rec["id"]
        districts = await self._districts(rbac, query)
        cases, nets = await self._rsk_scope(rbac, query)
        extras = query.extras or {}
        net = None
        if nets:
            wanted = extras.get("network")
            net = next((n for n in nets if (n.get("network_id") or n.get("id")) == wanted), nets[0]) if wanted else nets[0]
            net = mask_network(net, rbac.get("role"))
        recovery = recovery_pipeline(cases)
        graph = None
        if net:
            graph = {
                "nodes": net.get("nodes") or [],
                "edges": net.get("edges") or [],
                "network_id": net.get("network_id"),
                "name": net.get("name"),
                "cycle_count": net.get("cycle_count"),
                "district": net.get("district"),
            }
        is_rsk = canonical.startswith("RSK")
        return _as_contract(MetricDriversResponse, {
            "metric_id": canonical,
            "kind": "risk" if is_rsk else "network",
            "drivers": reason_pareto(cases) if is_rsk else network_driver_rows(),
            "related": rec.get("driver_metrics"),
            "attribution": "descriptive",
            "waterfall": leakage_waterfall(cases) if is_rsk else [],
            "waterfall_title": "Potential exposure by indicator (₹ Lakh)",
            "funnel": risk_funnel(cases) if is_rsk else [],
            "funnel_title": "Alert → review → confirmation (case mart only; not screened volume)",
            "heatmap": reason_heatmap(districts, cases) if is_rsk else network_heatmap(districts, nets),
            "heatmap_title": "District × reason" if is_rsk else "District × network severity",
            "heatmap_col": "riskReason" if is_rsk else "severity",
            "histogram": score_histogram(cases) if is_rsk else [],
            "confidence_histogram": confidence_histogram(cases) if is_rsk else [],
            "fp_trend": fp_trend(cases) if is_rsk else [],
            "recovery_trend": recovery_trend(cases) if is_rsk else [],
            "recovery": recovery if is_rsk else None,
            "network_graph": graph,
            "centrality": centrality_ranking(net) if net else [],
            "shared_identifiers": shared_identifier_rows(net) if net else [],
            "clusters": community_clusters(net) if net else [],
            "cycle_flags": cycle_flags(nets),
            "geo_concentration": geo_concentration(nets) if not is_rsk else [],
            "exposure_pareto": exposure_pareto(nets) if not is_rsk else [],
            "investigation_timeline": (
                [
                    {
                        "name": n.get("network_id") or n.get("id") or n.get("name"),
                        "date": n.get("updated") or n.get("created") or n.get("opened"),
                        "status": n.get("status") or extras.get("investigationStatus") or "Lead",
                        "value": n.get("risk_score") or 0,
                        "event": n.get("status") or "Lead",
                    }
                    for n in (nets or [])
                    if not extras.get("investigationStatus") or (n.get("status") or "") == extras.get("investigationStatus")
                ][:40]
                if not is_rsk else []
            ),
            "note": "Analytical lead only — not an official finding. Human review required; no automatic allegation, penalty, or refusal.",
        })

    async def _cx_drivers(self, rec: dict, rbac: dict, query: MetricQuery) -> dict:
        canonical = rec["id"]
        if canonical.startswith("CIT"):
            journey = await self.db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
            return _as_contract(MetricDriversResponse, {
                "metric_id": canonical, "kind": "citizen",
                "drivers": call_driver_rows(journey),
                "funnel": journey_funnel(journey),
                "funnel_title": "Citizen journey drop-off (statewide journey mart)",
                "heatmap": friction_heatmap(journey),
                "heatmap_title": "Stage × friction",
                "lifecycle": grievance_lifecycle(),
                "conversion": stage_conversion(journey),
                "languages": language_rows(journey),
                "attribution": "descriptive",
                "note": "Journey funnel is a statewide fixture. Language split from citizen_journey. Human review required.",
            })
        if canonical.startswith("PAY"):
            related = {}
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
                slots = await self._slots(rbac, query)
                sros = await self._scoped_sros(rbac, query)
                pack = _aggregate(docs, slots, sros, query.fy if query else None)
                related = pack[1] if isinstance(pack, tuple) and len(pack) > 1 else (pack.get("related") or {})
            except Exception:
                related = {}
            return _as_contract(MetricDriversResponse, {
                "metric_id": canonical, "kind": "payment",
                "drivers": channel_mix(docs) or [{"driver": k, "impact": v, "attribution": "descriptive"} for k, v in (related.get("recon") or {}).items()],
                "waterfall": recon_waterfall(related),
                "waterfall_title": "Challan / defacement / bank (₹ Cr)",
                "funnel": payment_chain_funnel(related),
                "funnel_title": "Challan → bank → defacement",
                "attribution": "descriptive",
                "note": "PAY-01 catalog is challan count, not MIS ₹ Cr. 3-way gap is challan − bank. Channel mix is online vs office from facts.",
            })
        zones = await self._asr_zones(rbac, query)
        return _as_contract(MetricDriversResponse, {
            "metric_id": canonical, "kind": "asr",
            "drivers": [{"driver": z.get("zone_code"), "impact": z.get("divergence_pct"), "attribution": "descriptive"} for z in zones[:12]],
            "scatter": asr_scatter(zones),
            "histogram": asr_price_histogram(zones),
            "confidence": asr_confidence_histogram(zones),
            "attribution": "descriptive",
            "note": "Market vs ASR from asr_zones. Simulation is advisory — not an automatic revision.",
        })

    async def _plat_drivers(self, rec: dict, rbac: dict, query: MetricQuery) -> dict:
        canonical = rec["id"]
        connectors, incidents, docs = [], [], []
        try:
            connectors = await self.db.connector_status.find({}, {"_id": 0}).to_list(50)
        except Exception:
            connectors = []
        try:
            incidents = await self.db.incidents.find({}, {"_id": 0}).to_list(50)
        except Exception:
            incidents = []
        try:
            docs = await self._facts_docs(rbac, query)
        except Exception:
            docs = []
        pack = None
        try:
            slots = await self._slots(rbac, query)
            sros = await self._scoped_sros(rbac, query)
            pack = _aggregate(docs, slots, sros, query.fy if query else None)
        except Exception:
            pack = None
        breakdowns = pack[2] if isinstance(pack, tuple) and len(pack) > 2 else {}
        districts = await self._districts(rbac, query)
        if canonical.startswith("SYS"):
            return _as_contract(MetricDriversResponse, {
                "metric_id": canonical, "kind": "system",
                "drivers": dependency_rows(connectors),
                "connectors": connector_scorecard(connectors),
                "attribution": "descriptive",
                "note": "Availability stays the certify constant. Incident MTTR overlays SYS-04 when present.",
            })
        return _as_contract(MetricDriversResponse, {
            "metric_id": canonical, "kind": "quality",
            "drivers": field_completeness(breakdowns),
            "heatmap": quality_heatmap(districts, docs),
            "heatmap_title": "District × quality field (missing_fields)",
            "heatmap_col": "qualityDimension",
            "connectors": connector_scorecard(connectors),
            "attribution": "descriptive",
            "note": "DQA-07 overlays MIS missing %. Completeness/timeliness stay certify constants.",
        })

    async def exceptions(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        canonical = rec["id"]
        try:
            limit = min(max(int(params.get("limit") or EXCEPTIONS_DEFAULT), 1), EXCEPTIONS_MAX)
            offset = max(int(params.get("offset") or 0), 0)
        except (TypeError, ValueError):
            limit, offset = EXCEPTIONS_DEFAULT, 0
        q = self._mongo_scope(rbac)
        rows = []
        total = None
        breach_off = None
        if canonical.startswith(("RSK", "NW")):
            cases, nets = await self._rsk_scope(rbac, query)
            if canonical.startswith("RSK"):
                rows = review_queue(cases, metric_id=canonical)
            else:
                rows = network_queue(nets, metric_id=canonical)
            for r in rows:
                if rbac.get("role") and rbac.get("role") != "IGR-HQ":
                    r["owner"] = "masked"
            rows, total, breach_off = page_exceptions(rows, offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "risk_case" if canonical.startswith("RSK") else "network", "count": len(rows)})
        elif canonical.startswith("CIT"):
            rows, total, breach_off = page_exceptions(grievance_queue(metric_id=canonical), offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "grievance", "count": len(rows)})
        elif canonical.startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
            rows = [{
                "id": z.get("zone_code"), "title": z.get("zone_code"), "district": z.get("district"),
                "severity": "High" if (z.get("divergence_pct") or 0) > 25 else "Medium",
                "status": z.get("recommendation"), "score": z.get("divergence_pct"),
                "reason": z.get("recommendation"), "metric": canonical,
                "recommended_action": "Committee review — simulation is advisory",
                "human_review_required": True,
            } for z in zones if z.get("recommendation") == "Revise Up"]
            rows, total, breach_off = page_exceptions(rows, offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "asr_zone", "count": len(rows)})
        elif canonical.startswith("PAY"):
            docs = []
            try:
                docs = await self._facts_docs(rbac, query)
            except Exception:
                docs = []
            rows, total, breach_off = page_exceptions(paid_not_defaced_queue(docs, metric_id=canonical), offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "payment", "count": len(rows)})
        elif canonical.startswith("SYS"):
            incidents = []
            try:
                incidents = await self.db.incidents.find({}, {"_id": 0}).to_list(50)
            except Exception:
                incidents = []
            rows, total, breach_off = page_exceptions(incident_queue(incidents), offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "incident", "count": len(rows)})
        elif canonical.startswith("DQA"):
            connectors = await self.db.connector_status.find({}, {"_id": 0}).to_list(50)
            rows = [{
                "id": c.get("id"), "title": c.get("name"), "status": c.get("status"),
                "severity": "High" if (c.get("status") or "") not in ("live", "certified-sandbox", "sandbox-live") else "Medium",
                "metric": canonical, "recommended_action": "Steward review",
                "human_review_required": True,
            } for c in connectors]
            rows, total, breach_off = page_exceptions(rows, offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "connector", "count": len(rows)})
        elif canonical.startswith(("PEN", "SRV", "CAP")):
            q = dict(self._mongo_scope(rbac))
            if query.district:
                q["district"] = query.district
            refunds, work, sros = [], [], []
            try:
                refunds = await self.db.refund_cases.find(q, {"_id": 0}).to_list(400)
            except Exception:
                refunds = []
            try:
                work = await self.db.cases.find(q, {"_id": 0}).to_list(80)
            except Exception:
                work = []
            try:
                sros = await self._scoped_sros(rbac, query)
            except Exception:
                sros = []
            pool = refunds if canonical.startswith(("PEN-07", "PEN-08")) else (list(refunds) + list(work))
            age_wanted = (query.extras or {}).get("ageBucket")
            if age_wanted:
                pool = [c for c in pool if case_in_age_bucket(c, age_wanted)]
            if canonical.startswith("CAP"):
                overloaded = [s for s in sros if (s.get("utilisation") or 0) > 100]
                rows = [{
                    "id": s.get("code"), "title": s.get("name"), "district": s.get("district"),
                    "severity": "High", "status": "Overloaded", "metric": canonical,
                    "stage": "Counter", "age_days": None, "remaining_sla": None,
                    "owner": None, "recommended_action": "Review staffing — simulation is advisory",
                    "human_review_required": True,
                } for s in overloaded]
            elif canonical.startswith("SRV"):
                slow = sorted(sros, key=lambda s: -(s.get("wait_p90") or 0))
                rows = [{
                    "id": s.get("code"), "title": s.get("name"), "district": s.get("district"),
                    "severity": "High" if (s.get("wait_p90") or 0) >= 60 else "Medium",
                    "status": "High wait", "metric": canonical,
                    "stage": "Appointment", "owner": None,
                    "recommended_action": "Inspect slot mix / no-show — human review required",
                    "human_review_required": True,
                } for s in slow]
            else:
                rows = breach_queue(pool, metric_id=canonical)
            rows, total, breach_off = page_exceptions(rows, offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "ops_queue", "count": len(rows)})
        elif canonical.startswith(("REV", "REG")):
            _, key = query.geo_tuple()
            txns = sample_transactions(key, query.article, rbac.get("role"))
            mapped = [{"id": t.get("id"), "title": t.get("article"), "district": t.get("district"),
                       "severity": "High" if (t.get("consideration") not in (None, "masked") and str(t.get("consideration")).startswith("≥")) else "Medium",
                       "status": t.get("status"), "metric": canonical} for t in txns]
            rows, total, breach_off = page_exceptions(mapped, offset, limit)
            await log_event(actor=user, action="view", resource="metric_exceptions", resource_id=canonical,
                            meta={"kind": "transaction", "count": len(rows)})
        else:
            cq = {"metric": {"$in": [canonical, metric_id]}}
            cq.update(q)
            cases = await self.db.cases.find(cq, {"_id": 0}).sort("updated_at", -1).skip(offset).to_list(limit)
            if not cases and offset == 0:
                cases = await self.db.cases.find(q, {"_id": 0}).sort("updated_at", -1).to_list(min(20, limit))
            rows = [{"id": c.get("id"), "title": c.get("title"), "district": c.get("district"),
                     "severity": c.get("severity"), "status": c.get("status"), "metric": c.get("metric")}
                    for c in cases]
        payload = {
            "metric_id": canonical, "exceptions": rows, "count": len(rows),
            "limit": limit, "offset": offset,
        }
        if total is not None:
            payload["total"] = total
        if breach_off is not None:
            payload["first_breach_offset"] = breach_off
        return _as_contract(MetricExceptionResponse, payload)

    async def evidence(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        canonical = rec["id"]
        q = self._mongo_scope(rbac)
        items = []
        if canonical.startswith(("REV", "REG")):
            _, key = query.geo_tuple()
            txns = sample_transactions(key, query.article, rbac.get("role"))
            items = [{"type": "transaction", **t} for t in txns]
            await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical,
                            meta={"kind": "transaction", "count": len(items), "masked": rbac.get("role") != "IGR-HQ"})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "note": "Sample ledger — PII stripped; consideration bands for non-HQ. Decision-support, not an official finding.",
            })
        if canonical.startswith(("SRV", "PEN", "CAP")):
            q = dict(self._mongo_scope(rbac))
            if query.district:
                q["district"] = query.district
            extras = query.extras or {}
            if extras.get("slot"):
                q["slot"] = extras["slot"]
            if extras.get("officer"):
                q["officer"] = extras["officer"]
            try:
                cases = await self.db.refund_cases.find(q, {"_id": 0}).to_list(40)
            except Exception:
                cases = []
            if not cases:
                try:
                    cases = await self.db.cases.find(q, {"_id": 0}).to_list(40)
                except Exception:
                    cases = []
            if extras.get("slot") and not cases:
                try:
                    slots = await self._slots(rbac, query)
                    items = [{
                        "type": "appointment",
                        "id": s.get("id") or f"{s.get('sro')}-{s.get('slot')}-{s.get('date')}",
                        "title": f"Slot {s.get('slot')}",
                        "detail": f"{s.get('sro') or ''} · used {s.get('used')} / {s.get('capacity')}",
                        "slot": s.get("slot"),
                        "district": s.get("district"),
                        "sro": s.get("sro") or s.get("code"),
                        "date": s.get("date"),
                    } for s in slots if (s.get("slot") or "") == extras.get("slot")]
                    await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical,
                                    meta={"kind": "appointment_slot", "count": len(items)})
                    return _as_contract(MetricEvidenceResponse, {
                        "metric_id": canonical, "evidence": items,
                        "note": "Appointment slot evidence from appointment_slots. Human review required.",
                    })
                except Exception:
                    items = []
            items = []
            for c in cases:
                row = mask_case(c, rbac.get("role"))
                row["timeline"] = case_timeline(c)
                items.append(row)
            await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical,
                            meta={"kind": "case", "count": len(items), "masked": rbac.get("role") != "IGR-HQ"})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "note": "Case timeline is descriptive. Predicted breach bands are age-based, not a legal finding. Human review required.",
            })
        if canonical.startswith("CIT"):
            journey = await self.db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
            items = [{"type": "funnel_stage", **r} for r in journey_funnel(journey)]
            await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical, meta={"kind": "journey"})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "note": "Statewide journey fixture. Decision-support — not an official finding.",
            })
        if canonical.startswith("PAY"):
            related = {}
            try:
                docs = await self._facts_docs(rbac, query)
                slots = await self._slots(rbac, query)
                sros = await self._scoped_sros(rbac, query)
                pack = _aggregate(docs, slots, sros, query.fy if query else None)
                related = pack[1] if isinstance(pack, tuple) and len(pack) > 1 else {}
            except Exception:
                related = {}
            items = [{"type": "recon", **(related.get("recon") or {})}]
            await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical, meta={"kind": "recon"})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "note": "Facts recon. PAY-01 catalog is count, not MIS ₹ Cr.",
            })
        if canonical.startswith(("ZONE", "PEER", "AREA")):
            zones = await self._asr_zones(rbac, query)
            extras = query.extras or {}
            zone_code = extras.get("zone")
            if zone_code:
                zone = next((z for z in zones if z.get("zone_code") == zone_code), None)
                items = comparable_rows(zone or {}) if zone else []
                note = f"Comparables for zone {zone_code} from asr_zones.comparable_count — count-only, no invented sale IDs."
            else:
                items = zone_rows(zones)[:20]
                note = "Zone evidence from asr_zones. Select a zone for comparables. Simulation is advisory."
            await log_event(actor=user, action="view", resource="metric_evidence", resource_id=canonical, meta={"kind": "asr_zone", "count": len(items)})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "note": note,
            })
        if canonical.startswith(("RSK", "NW")):
            cases, nets = await self._rsk_scope(rbac, query)
            extras = query.extras or {}
            items = []
            explain = None
            graph = None
            if canonical.startswith("RSK"):
                for c in cases[:20]:
                    row = mask_risk_case(c, rbac.get("role"))
                    row["explainability"] = explainability(c)
                    items.append(row)
                if cases:
                    explain = explainability(cases[0])
            else:
                wanted = extras.get("network")
                chosen = next((n for n in nets if (n.get("network_id") or n.get("id")) == wanted), nets[0] if nets else None)
                pack = None
                if chosen:
                    masked = mask_network(chosen, rbac.get("role"))
                    graph = {"nodes": masked.get("nodes") or [], "edges": masked.get("edges") or [], "network_id": masked.get("network_id")}
                    pack = investigative_pack(chosen, rbac.get("role"))
                    items.append({
                        "type": "network",
                        "id": masked.get("network_id") or masked.get("id"),
                        "district": masked.get("district"),
                        "status": masked.get("status"),
                        "severity": masked.get("severity"),
                        "score": masked.get("risk_score"),
                        "language": "analytical lead",
                    })
                    for nd in (masked.get("nodes") or [])[:12]:
                        items.append({"type": "entity", "id": nd.get("id"), "title": nd.get("label"), "entityType": nd.get("type"), "score": nd.get("risk")})
                await log_event(actor=user, action="inspect", resource="fraud_network",
                                resource_id=(chosen or {}).get("network_id") or canonical,
                                meta={"kind": "network", "masked": rbac.get("role") != "IGR-HQ"})
                return _as_contract(MetricEvidenceResponse, {
                    "metric_id": canonical, "evidence": items,
                    "network_graph": graph,
                    "investigative_pack": pack,
                    "note": "Investigative lead only — not an official finding. Party labels masked for non-HQ. Human review required; no automatic allegation.",
                })
            await log_event(actor=user, action="inspect", resource="risk_case", resource_id=canonical,
                            meta={"kind": "risk_case", "masked": rbac.get("role") != "IGR-HQ", "count": len(items)})
            return _as_contract(MetricEvidenceResponse, {
                "metric_id": canonical, "evidence": items,
                "explainability": explain,
                "comparables": (explain or {}).get("comparables") or [],
                "note": "Analytical lead only — not an official finding. Human review required; no automatic allegation, penalty, or refusal.",
            })
        conn = await self.db.connector_status.find({}, {"_id": 0}).to_list(20)
        items.append({"type": "connectors", "count": len(conn), "statuses": conn[:8]})
        return _as_contract(MetricEvidenceResponse, {
            "metric_id": canonical, "evidence": items,
            "note": "Decision-support evidence — not an official finding.",
        })

    async def lineage(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        connectors = await self.db.connector_status.find({}, {"_id": 0}).to_list(30)
        sample_id = None
        try:
            docs = await self._facts_docs(rbac, query)
            if docs:
                sample_id = docs[0].get("id")
                if rbac.get("role") != "IGR-HQ":
                    sample_id = "masked"
        except Exception:
            sample_id = None
        chain = lineage_chain(rec, connectors, sample_id)
        lineage_rows = []
        try:
            lineage_rows = await self.db.lineage.find({}, {"_id": 0}).sort("ts", -1).to_list(20)
        except Exception:
            lineage_rows = []
        mid = rec["id"]
        overlay_hold = mid in OVERLAY_HOLD_IDS
        col = collision_for(mid)
        # Overlay holds are never silent certify matches; other certified IDs report match
        # unless CROSSWALK marks a semantic/governed conflict.
        if overlay_hold:
            certify_match = False
        elif col and col.get("status") in ("semantic_gap", "governed_conflict"):
            certify_match = False
        else:
            certify_match = bool(rec.get("certified")) and (rec.get("certification_status") or "certified") == "certified"
        return _as_contract(MetricLineageResponse, {
            "metric_id": mid,
            "formula": rec.get("formula"),
            "source_systems": rec.get("source_systems"),
            "source_datasets": rec.get("source_datasets"),
            "grain": rec.get("grain"),
            "refresh_frequency": rec.get("refresh_frequency"),
            "metric_version": rec.get("metric_version"),
            "as_of": CERTIFIED_AS_OF,
            "connectors": connectors,
            "transform": "districts_mart → compute_kpi_snapshot / MetricService → stamp_kpis",
            "chain": chain,
            "records": lineage_rows[:8],
            "sample_record": sample_id,
            "overlay_hold": overlay_hold,
            "certify_match": certify_match,
            "collision_status": (col or {}).get("status"),
        })

    async def related(self, user: dict, metric_id: str) -> dict:
        rec = self.authorize(user, metric_id)
        related = []
        for rid in rec.get("related_metrics") or []:
            if is_known(rid):
                r = self.definition(rid)
                related.append({"id": r["id"], "label": r["label"], "unit": r["unit"], "module": r["module"]})
        return {"metric_id": rec["id"], "related": related, "edges": rec.get("relation_edges") or []}

    async def compare(self, user: dict, metric_id: str, params: dict, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = await self._districts(rbac, query)
        value, snap = await self._snapshot_value(rbac, rec["id"], districts, query)
        all_d = filter_districts(await self.db.districts.find({}, {"_id": 0}).to_list(200), rbac)
        state_value, _ = await self._snapshot_value(rbac, rec["id"], all_d, None)
        peer = None
        if query.compare_to and not FY_RE.match(query.compare_to):
            peer_rows = [d for d in all_d if d.get("name") == query.compare_to]
            if peer_rows:
                peer_val, _ = await self._snapshot_value(rbac, rec["id"], peer_rows, None)
                peer = {"name": query.compare_to, "value": peer_val, "kind": "district"}
            elif rec["id"].startswith(("SRV", "PEN", "CAP", "RSK", "NW")):
                sros = await self._scoped_sros(rbac, None)
                match = [s for s in sros if s.get("code") == query.compare_to or s.get("name") == query.compare_to]
                if match:
                    peer = {"name": match[0].get("name") or match[0].get("code"), "value": sro_metric_value(match[0], rec["id"]), "kind": "sro"}
        tgt = None
        if rec["id"] in ("REV-06", "REV-08", "REV-09", "REV-10"):
            tgt = round(sum(d.get("target_cr") or 0 for d in districts), 2)
        forecast = snap.get("REV-10") if rec["id"].startswith("REV") else None
        pack = self.build_compare(rec, value, snap, query.fy, query.compare_to, target=tgt, forecast=forecast, state_value=state_value, peer=peer)
        # Achievement × YoY league (Command Centre movers analogue — no new KPI IDs)
        league = []
        for d in districts:
            name = d.get("name")
            if not name:
                continue
            league.append({
                "name": name,
                "division": d.get("division"),
                "achievement": _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
                "growth_yoy": d.get("growth_yoy") or 0,
                "revenue_cr": d.get("revenue_cr"),
            })
        pack["league"] = sorted(league, key=lambda r: -(r.get("achievement") or 0))
        return pack

    async def narrative(self, user: dict, metric_id: str, body: dict | None, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, body or {}, user, perspective)
        districts = await self._districts(rbac, query)
        value, snap = await self._snapshot_value(rbac, rec["id"], districts, query)
        geo = query.geo_key or "Maharashtra"
        ranked = sorted(
            districts,
            key=lambda d: -(self._geo_value(d, rec["id"]) or 0),
        )
        top = ", ".join((d.get("name") or "") for d in ranked[:5] if d.get("name")) or "n/a"
        tgt = snap.get("REV-08") if rec["id"].startswith("REV") else None
        official = f"{value} {rec.get('unit') or ''}".strip()
        fallback = (
            f"Official calculation ({rec['id']} {rec.get('label')}): {official} "
            f"for {geo} in {query.fy or 'current FY'} using formula `{rec.get('formula')}`. "
            f"Largest contributing districts in this authorised scope: {top}. "
            + (f"Target achievement (REV-08 snapshot) {tgt}%. " if tgt is not None else "")
            + "Generated narrative is decision-support only and is not the official metric value. "
            "It uses authorised aggregates for the current filters; it cannot bypass RBAC."
        )
        lang = (body or {}).get("lang") or "en"
        lang_name = "Marathi" if lang == "mr" else "Hindi" if lang == "hi" else "English"
        system = (
            "You are the MAHA-NONDANI Copilot. Rewrite the governed metric narrative for IGR officers. "
            "Do not change the official value, formula, FY, geography, or district names. "
            "Do not invent measures that are not in the source text. "
            f"Respond in {lang_name}. Treat the rewrite as generated decision-support, not the official calculation. "
            f"Official value: {official}. Formula: {rec.get('formula')}."
        )
        live_text, live_err = await complete_mistral(system, fallback)
        merged = merge_live_narrative(fallback, live_text, live_err)
        await log_event(
            actor=user,
            action="copilot",
            resource="metric",
            resource_id=rec["id"],
            meta={"fy": query.fy, "geo": geo, "districts": len(districts), "live": merged["live"], "source": merged["source"]},
        )
        disclaimer = (
            "Generated narrative (live model). Official value and formula are shown separately. Decision-support only."
            if merged["live"]
            else "Generated narrative (template fallback). Official value and formula are shown separately. Live model is used when MISTRAL_API_KEY is set. Decision-support only."
        )
        return {
            "metric_id": rec["id"],
            "reply": merged["reply"],
            "official_value": value,
            "unit": rec.get("unit"),
            "formula": rec.get("formula"),
            "degraded": merged["degraded"],
            "generated": True,
            "live": merged["live"],
            "source": merged["source"],
            "confidence": 0.8 if merged["live"] else 0.62,
            "disclaimer": disclaimer,
            "scope": {
                "fy": query.fy, "geoLevel": query.geo_level, "geoKey": query.geo_key,
                "district": query.district, "division": query.division, "sro": query.sro,
            },
        }

    async def action(self, user: dict, metric_id: str, body) -> dict:
        rec = self.authorize(user, metric_id)
        require_perm(user, "cases", "write")
        created = await create_case_doc(CreateCase(
            title=getattr(body, "title", None) or f"Review {rec.get('label')} ({rec['id']})",
            module=rec.get("module") or "executive",
            severity=getattr(body, "severity", None) or "High",
            division=getattr(body, "division", None),
            district=getattr(body, "district", None),
            metric=rec["id"],
            notes=getattr(body, "note", None),
        ), user)
        await log_event(actor=user, action="create", resource="case", resource_id=created.get("id") if isinstance(created, dict) else None,
                        meta={"metric": rec["id"]})
        return created

    async def review(self, user: dict, metric_id: str, body) -> dict:
        rec = self.authorize(user, metric_id)
        if not rec["id"].startswith(("RSK", "NW")):
            raise InvalidFilter("Human review capture is available on RSK and NW metrics", metric_id=rec["id"], extra={"filter": "review"})
        require_perm(user, "cases", "write")
        decision = (getattr(body, "decision", None) or "").strip()
        reason = getattr(body, "reason", None)
        override_reason = getattr(body, "override_reason", None)
        err = validate_review_decision(decision, reason, override_reason)
        if err:
            raise InvalidFilter(err, metric_id=rec["id"], extra={"filter": "decision"})
        case_id = getattr(body, "case_id", None)
        network_id = getattr(body, "network_id", None)
        if not case_id and not network_id:
            raise InvalidFilter("case_id or network_id is required", metric_id=rec["id"], extra={"filter": "case_id"})
        now = datetime.now(timezone.utc).isoformat()
        status = REVIEW_STATUS_MAP.get(decision)
        doc = {
            "id": str(uuid.uuid4()),
            "metric_id": rec["id"],
            "case_id": case_id,
            "network_id": network_id,
            "decision": decision,
            "reason": (reason or "").strip(),
            "override_reason": ((override_reason or "").strip() or None),
            "reviewer": user.get("email"),
            "ts": now,
            "case_status": status,
            "note": "Human decision only — not an automatic allegation, penalty, or refusal.",
        }
        await self.db.risk_reviews.insert_one(doc)
        if case_id and status:
            await self.db.risk_cases.update_one(
                {"$or": [{"id": case_id}, {"case_no": case_id}]},
                {"$set": {
                    "status": status,
                    "reviewed_by": user.get("email"),
                    "reviewed_at": now,
                    "review_reason": doc["reason"],
                    "override_reason": doc["override_reason"],
                }},
            )
        created = await create_case_doc(CreateCase(
            title=f"Human review ({decision}): {case_id or network_id}",
            module="risk" if rec["id"].startswith("RSK") else "fraud",
            severity="High",
            division=getattr(body, "division", None),
            district=getattr(body, "district", None),
            metric=rec["id"],
            notes=doc["reason"],
        ), user)
        await log_event(
            actor=user, action="review",
            resource="risk_case" if case_id else "fraud_network",
            resource_id=case_id or network_id,
            meta={"decision": decision, "metric": rec["id"], "override": bool(doc["override_reason"])},
        )
        return {
            "id": doc["id"],
            "metric_id": rec["id"],
            "case_id": case_id,
            "network_id": network_id,
            "decision": decision,
            "reason": doc["reason"],
            "override_reason": doc["override_reason"],
            "reviewer": doc["reviewer"],
            "ts": now,
            "case_status": status,
            "work_case_id": created.get("id"),
            "automatic_allegation": False,
            "automatic_penalty": False,
            "automatic_refusal": False,
            "note": doc["note"],
        }

    async def simulate(self, user: dict, metric_id: str, body, params: dict | None, perspective: str | None) -> dict:
        rec, rbac, query = self.parse(metric_id, params or {}, user, perspective)
        canonical = rec["id"]
        if canonical.startswith(("ZONE", "PEER", "AREA")):
            code = getattr(body, "zone_code", None) or (query.extras or {}).get("zone")
            if not code:
                raise InvalidFilter("Select a zone to simulate", metric_id=canonical, extra={"filter": "zone_code"})
            zone = await self.db.asr_zones.find_one({"zone_code": code}, {"_id": 0})
            if not zone:
                raise InvalidFilter(f"Zone not found: {code}", metric_id=canonical, extra={"filter": "zone_code"})
            allowed = await self._asr_zones(rbac, query)
            if code not in {z.get("zone_code") for z in allowed} and rbac.get("role") != "IGR-HQ":
                raise UnauthorizedScope("Zone is outside your jurisdiction", metric_id=canonical, extra={"requested": code})
            pct = float(getattr(body, "proposed_change_pct", 0) or 0)
            result = simulate_asr(zone, pct)
            result["human_review_required"] = True
            return result
        if not canonical.startswith(("SRV", "PEN", "CAP")):
            raise InvalidFilter("Simulation is available on SRV, PEN, CAP, and ASR metrics only", metric_id=canonical, extra={"filter": "simulate"})
        code = getattr(body, "sro_code", None) or query.sro
        if not code:
            raise InvalidFilter("Select an SRO to simulate", metric_id=canonical, extra={"filter": "sro_code"})
        sro = await self.db.sros.find_one({"code": code}, {"_id": 0})
        if not sro:
            raise InvalidFilter(f"SRO not found: {code}", metric_id=canonical, extra={"filter": "sro_code"})
        allowed = {s.get("code") for s in filter_sros([sro], rbac)}
        if code not in allowed:
            raise UnauthorizedScope("SRO is outside your jurisdiction", metric_id=canonical, extra={"requested": code})
        added_staff = max(0, min(int(getattr(body, "added_staff", 0) or 0), 50))
        added_counters = max(0, min(int(getattr(body, "added_counters", 0) or 0), 20))
        extended_hours = max(0, min(int(getattr(body, "extended_hours", 0) or 0), 12))
        result = simulate_office(
            sro, added_staff=added_staff, added_counters=added_counters, extended_hours=extended_hours,
        )
        if getattr(body, "redistribute", False):
            sros = await self._scoped_sros(rbac, query)
            result["redistribute"] = redistribute_descriptive(sros)
        result["metric_id"] = canonical
        result["observed"] = result.get("before")
        result["simulation"] = result.get("after")
        result["human_review_required"] = True
        result["disclaimer"] = "Simulation vs observed. Does not create legal or administrative action. Human review required."
        await log_event(actor=user, action="simulate", resource="metric", resource_id=canonical, meta={"sro": code})
        return result

    async def export_pack(self, user: dict, metric_id: str, params: dict, perspective: str | None, fmt: str = "csv"):
        rec = self.authorize(user, metric_id, action="export")
        require_perm(user, rec.get("module") or "executive", "export")
        _rec, rbac, query = self.parse(metric_id, params, user, perspective)
        districts = await self._districts(rbac, query)
        kind = (fmt or "csv").lower()
        if kind not in ("csv", "xlsx", "pdf"):
            raise InvalidFilter("Export format must be csv, xlsx, or pdf", metric_id=rec["id"], extra={"filter": "format"})
        identity = identity_pairs(rec, query)
        rows = table_rows(districts, rec["id"], self._geo_value)
        chart_sections = None
        if kind == "pdf":
            chart_sections = [{
                "title": "Geography",
                "columns": ["District", "Value", "Achievement_%"],
                "rows": [
                    [
                        d.get("name"),
                        self._geo_value(d, rec["id"]),
                        _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
                    ]
                    for d in districts
                    if d.get("name")
                ],
            }]
            identity = list(identity) + [("Chart table mode", "Geography serialized as table — not a screenshot")]
        payload, media, suffix = render_pack(
            kind, identity, rows, officer=user.get("email") or "", scope=rbac, chart_sections=chart_sections,
        )
        await log_event(
            actor=user,
            action="export",
            resource="metric",
            resource_id=rec["id"],
            meta={"rows": len(districts), "format": kind},
        )
        filename = f"{rec['id']}_export.{suffix}"
        return payload, rec["id"], media, filename

    async def export_csv(self, user: dict, metric_id: str, params: dict, perspective: str | None):
        payload, canonical, _media, _name = await self.export_pack(user, metric_id, params, perspective, "csv")
        return payload, canonical


_SERVICE: MetricService | None = None


def metric_service() -> MetricService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = MetricService()
    return _SERVICE
