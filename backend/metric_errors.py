"""Governed metric-engine errors. HTTP mapping is stable for clients."""
from __future__ import annotations

from fastapi import HTTPException


class MetricError(Exception):
    code = "metric_error"
    http_status = 400

    def __init__(self, message: str, *, metric_id: str | None = None, extra: dict | None = None):
        super().__init__(message)
        self.message = message
        self.metric_id = metric_id
        self.extra = extra or {}

    def payload(self) -> dict:
        body = {"code": self.code, "message": self.message}
        if self.metric_id:
            body["metric_id"] = self.metric_id
        body.update(self.extra)
        return body

    def to_http(self) -> HTTPException:
        return HTTPException(status_code=self.http_status, detail=self.payload())


class UnknownMetric(MetricError):
    code = "unknown_metric"
    http_status = 404


class DeprecatedMetric(MetricError):
    """Raised only when a retired id has no alias. Aliases still resolve 200."""
    code = "deprecated_metric"
    http_status = 410


class InvalidFilter(MetricError):
    code = "invalid_filter"
    http_status = 400


class UnauthorizedMetric(MetricError):
    code = "unauthorized"
    http_status = 403


class UnauthorizedScope(MetricError):
    code = "unauthorized_scope"
    http_status = 403


class DataUnavailable(MetricError):
    code = "data_unavailable"
    http_status = 422


class StaleData(MetricError):
    code = "stale_data"
    http_status = 409


class CalculationFailure(MetricError):
    code = "calculation_failure"
    http_status = 500
