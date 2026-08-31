# QA results

Filled during Phase 10 verification.

| Check | Result |
|-------|--------|
| Registry + family pytest | PASS — includes `test_phase10`, `test_sys_dqa`, `test_cit_pay_asr`, `test_risk_net`, `test_ops` |
| Clickability audit | PASS — 55/55 KpiCards have href; see CLICKABILITY_AUDIT.md |
| URL filter parse | PASS — fy, district, compare_to, article, dimension |
| Semantic validation | PASS |
| Frontend unit tests | PASS — `metricQuery.test.js` including URL round-trip |
| a11y-smoke | PASS including MetricDetail + `/metrics/:metricId` |
| Frontend production build | PASS (existing eslint warnings in NetworkGraph, ExecutiveWorkspaces, PendingLabs) |
| Aikido SAST | No findings. Opengrep runner error (`taint_intrafile`) — known. |
| Live API smoke | PASS — `test_metric_intel_smoke.py`: catalog 119, REV-06 summary returned |
| Live JWT geo RBAC | PASS — `test_rbac_jwt_smoke.py` + `e2e/04-rbac-jwt.spec.js`: HQ Nagpur 200; DIG `division=Nagpur` 403; JDR/SRO Nagpur 403 / Pune 200; JDR UI unauthorized panel |
| Certify RSK-04 field mapping | PASS — `test_certify_rsk04.py`: control total stays on `score`; seed `risk_score` dual-read only |
| PAY-01 count vs MIS ₹ Cr | PASS — catalog count; overlay 5,543 facts; MIS amount not applied; CROSSWALK `do_not_rename` |
| Exceptions offset pager | PASS — unit: `page_rows` + `exceptionsPageState`; UI `metric-exceptions-pager` / URL `offset` |
| Exception table windowing | PASS — `DataTable windowed` (`data-table-window`); no `react-window` / `@tanstack/react-virtual` |
| Overlay hold IDs (CIT-06 / PEER-03 / NW-03/05/06) | PASS — certify freeze retained; CROSSWALK `semantic_gap`; `retain_overlay_hold_ids` |
| Workspace + MIS tiles | PASS — 114+36 known IDs; href `/metrics/{id}`; 11 CROSSWALK collisions kept; `test_workspace_tiles.py` |
| pdf-dict-v2 | HOLD unsigned — live `pdf-dict-v1`; PAY-06 allocated in EXTRA_CATALOG (PAY-01 stays count); unallocated v2 IDs stay out of visuals; `test_pdf_dict_v2.py` |
| Network transactions collection | PASS — projected from transacted edges; no invented amount/beneficiary; edge fallback |
| Browser path smoke | PASS — `e2e/03-metric-path.spec.js` HQ Command Centre → REV-06 → district → SRO → Back; map + heatmap write `district=` / `article=` |
| Browser case → evidence path | PASS — `e2e/05-metric-case-evidence.spec.js` HQ Risk → RSK-04 → Pune → SRO (case code) → queue row → evidence → Back |
| Report-service PDF binary | PASS — `export.pdf` starts with `%PDF`; chart table mode (geography); `report_pack.pdf_signed` is false unless cert env; XLSX remains OOXML |
| Seed field hold (beneficiary / bank-name / P95 / 5xx) | PASS derived — not invented; `test_seed_field_hold.py`; certify `seed_field_hold.derived` |

Limitations: PDF pack is a native binary; PAdES only when production cert is provisioned. Office scorecard remains letterhead HTML. Signed full `pdf-dict-v2` rename packet remains unsigned (product hold).
