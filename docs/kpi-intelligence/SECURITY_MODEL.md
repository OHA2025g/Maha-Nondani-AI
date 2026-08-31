# Security model

- **Authentication:** JWT (`get_current_user`). Unauthenticated callers receive 401 on `/api/metrics`.
- **Authorisation:** `require_perm` / `can` on metric `module` (`metric_registry.module_for`). HQ `*` still applies. Catalog list requires `executive:read`. Export requires module `export` (or executive export).
- **Row scope:** `effective_scope` + `filter_districts` / SRO filter on geo, breakdown, exceptions, evidence, export, narrative. Statewide default for a district user is **clamped**, not 403. Explicit other-district is **403** `unauthorized_scope`.
- **Perspective:** header `X-Perspective` unchanged (HQ only).
- **Audit:** `view` catalog/summary; `export` CSV / XLSX / PDF (`format` in audit payload); `copilot` narrative; `inspect` risk/network evidence; `review` human decisions; `simulate` office/ASR.
- **PII:** metric APIs do not return Aadhaar/PAN. Copilot redacts 12-digit / PAN patterns. Non-HQ: risk assignee and network party labels `masked`; sample lineage record id masked.
- **AI:** `/api/metrics/{id}/narrative` runs `parse()` (same RBAC as summary). It cannot request another district. Output is labelled **generated**, not the official calculation.
- **Human governance:** review/actions never auto-allege, penalise, or refuse. Recommendations are advisory.
- **Classification:** `official-sensitive` on governed records.
- **URL tamper:** unsupported filters → 400; out-of-scope geo → 403; unknown metric → 404.
