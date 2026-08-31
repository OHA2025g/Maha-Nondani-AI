from fastapi import FastAPI, APIRouter, Depends, Request
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
import logging

from db import db, client
from auth import auth_router, seed_users, get_current_user
from analytics import router as analytics_router
from copilot import copilot_router
from audit import audit_router
from cases import cases_router, ensure_case_indexes
from exports import exports_router
from notifications import notifications_router
from ingest import ingest_router
from seed import seed_all, ensure_metric_indexes, ensure_network_transactions
from cj_journey_mart import ensure_cj_journey_mart
from platform_ext import platform_router
from wave_ext import wave_router
from admin_platform import admin_router
from pending_ext import pending_router
from gov_ext import gov_router
from mods_ext import mods_router
from certify import certify_router
from phase_b import phase_b_router
from mis import mis_router
from metric_intel import metric_intel_router
from cj_metric_intel import cj_router

app = FastAPI(title="MAHA-NONDANI AI")

base_router = APIRouter(prefix="/api")


@base_router.get("/")
async def root():
    return {"message": "MAHA-NONDANI AI API", "version": "3.2-phase-b"}


@base_router.get("/health")
async def health():
    return {"status": "ok"}


@base_router.post("/admin/reseed")
async def reseed(user=Depends(get_current_user)):
    await seed_all(force=True)
    return {"status": "reseeded"}


app.include_router(base_router)
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(copilot_router)
app.include_router(audit_router)
app.include_router(cases_router)
app.include_router(exports_router)
app.include_router(notifications_router)
app.include_router(ingest_router)
app.include_router(platform_router)
app.include_router(wave_router)
app.include_router(admin_router)
app.include_router(pending_router)
app.include_router(gov_router)
app.include_router(mods_router)
app.include_router(certify_router)
app.include_router(phase_b_router)
app.include_router(mis_router)
app.include_router(metric_intel_router)
app.include_router(cj_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=False,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def maintenance_and_rate(request: Request, call_next):
    path = request.url.path
    # Rate limit by IP (simple)
    if path.startswith("/api/") and request.method != "OPTIONS":
        from admin_platform import _rate_buckets, RATE_LIMIT_PER_MIN
        import time
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        bucket = _rate_buckets[ip]
        _rate_buckets[ip] = [t for t in bucket if now - t < 60]
        if len(_rate_buckets[ip]) >= RATE_LIMIT_PER_MIN:
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
        _rate_buckets[ip].append(now)

        flags = await db.platform_flags.find_one({"id": "global"}) or {}
        if flags.get("maintenance_mode") and request.method in ("POST", "PUT", "PATCH", "DELETE"):
            # Allow auth + admin flag toggles
            if not path.startswith("/api/auth/") and not path.startswith("/api/admin/flags"):
                return JSONResponse(
                    {"detail": "Maintenance mode — writes paused", "banner": "Scheduled maintenance window"},
                    status_code=503,
                )
    return await call_next(request)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("maha-nondani")


@app.on_event("startup")
async def startup():
    await seed_users()
    await seed_all()
    await ensure_cj_journey_mart()
    await ensure_case_indexes()
    await ensure_metric_indexes()
    await ensure_network_transactions()
    await db.audit_events.create_index([("ts", -1)])
    logger.info("MAHA-NONDANI AI startup complete")


@app.on_event("shutdown")
async def shutdown():
    client.close()
