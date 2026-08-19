"""Pydantic analytics contracts. Additive fields; keep `value` for existing UI."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class MetricIdentity(BaseModel):
    id: str
    canonical_id: str | None = None
    label: str | None = None
    unit: str | None = None
    domain: str | None = None
    family: str | None = None
    module: str | None = None


class MetricScope(BaseModel):
    geoLevel: str | None = None
    geoKey: str | None = None
    fy: str | None = None
    article: str | None = None
    urbanRural: str | None = None
    role: str | None = None
    division: str | None = None
    district: str | None = None


class MetricSummaryBody(BaseModel):
    value: Any = None
    current_value: Any = None
    target: Any = None
    variance: Any = None
    achievement: Any = None
    prior_period: Any = None
    yoy: Any = None
    forecast: Any = None
    status: str | None = None
    confidence: float | None = None
    freshness: str | None = None
    formatted: str | None = None
    unavailable: bool | None = None


class MetricSummaryResponse(BaseModel):
    metric: dict[str, Any]
    summary: dict[str, Any]
    scope: MetricScope
    period: str | None = None
    freshness: str | None = None
    as_of: str | None = None
    certification: str | None = Field(None, alias="certification_status")
    certification_status: str | None = None
    confidence: float | None = None
    degraded: bool | None = None
    degrade_reason: str | None = None
    stale: bool | None = None
    run_rate: dict[str, Any] | None = None

    model_config = {"extra": "allow", "populate_by_name": True}


class MetricSeriesPoint(BaseModel):
    period: str | None = None
    value: Any = None
    target: Any = None


class MetricSeriesResponse(BaseModel):
    metric_id: str
    series: list[dict[str, Any]]
    fy: str | None = None
    unit: str | None = None
    model_config = {"extra": "allow"}


class MetricBreakdownResponse(BaseModel):
    metric_id: str
    dimension: str | None = None
    next_level: str | None = None
    rows: list[dict[str, Any]] = []
    model_config = {"extra": "allow"}


class MetricGeoResponse(BaseModel):
    metric_id: str
    valueKey: str = "value"
    points: list[dict[str, Any]] = []
    model_config = {"extra": "allow"}


class MetricDistributionResponse(BaseModel):
    metric_id: str
    kind: str | None = None
    buckets: list[dict[str, Any]] = []
    model_config = {"extra": "allow"}


class MetricDriversResponse(BaseModel):
    metric_id: str
    kind: str | None = None
    drivers: list[dict[str, Any]] = []
    related: list[str] | None = None
    model_config = {"extra": "allow"}


class MetricExceptionResponse(BaseModel):
    metric_id: str
    exceptions: list[dict[str, Any]] = []
    count: int = 0
    model_config = {"extra": "allow"}


class MetricEvidenceResponse(BaseModel):
    metric_id: str
    evidence: list[dict[str, Any]] = []
    note: str | None = None
    model_config = {"extra": "allow"}


class MetricLineageResponse(BaseModel):
    metric_id: str
    formula: str | None = None
    source_systems: list[str] | None = None
    source_datasets: list[str] | None = None
    grain: str | None = None
    refresh_frequency: str | None = None
    metric_version: str | None = None
    as_of: str | None = None
    connectors: list[dict[str, Any]] | None = None
    transform: str | None = None
    model_config = {"extra": "allow"}


class MetricCompareResponse(BaseModel):
    metric_id: str
    model_config = {"extra": "allow"}


CONTRACTS = {
    "summary": MetricSummaryResponse,
    "series": MetricSeriesResponse,
    "breakdown": MetricBreakdownResponse,
    "geo": MetricGeoResponse,
    "distribution": MetricDistributionResponse,
    "drivers": MetricDriversResponse,
    "exceptions": MetricExceptionResponse,
    "evidence": MetricEvidenceResponse,
    "lineage": MetricLineageResponse,
    "compare": MetricCompareResponse,
}
