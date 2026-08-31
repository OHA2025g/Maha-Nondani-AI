# Citizen Journey KPI Registry

Governed **62** CJ-KPI metrics (`cj-kpi-v1`). Source: `backend/cj_metric_registry.py`.

| ID | Name | Family | Module | Unit | Direction | Target | Catalog analog | Formula |
|----|------|--------|--------|------|-----------|--------|----------------|---------|
| CJ-KPI-001 | Journey Starts | Journey | M2 | count | context | — | REG-08 | COUNT(valid journey_id starts) |
| CJ-KPI-002 | Journey Completion Rate | Journey | M1 | % | higher_is_better | 75.0 | SRV-01 | completed journeys / valid journey starts × 100 |
| CJ-KPI-003 | Abandonment Rate | Journey | M1 | % | lower_is_better | 20.0 | CIT-05 | abandoned journeys / valid journey starts × 100 |
| CJ-KPI-004 | Stage Conversion Rate | Journey | M2 | % | higher_is_better | — | — | next-stage users / current-stage users × 100 |
| CJ-KPI-005 | Stage Drop-Off Rate | Journey | M2 | % | lower_is_better | — | — | 1 - stage conversion rate |
| CJ-KPI-006 | First-Time Completion Rate | Journey | M1 | % | higher_is_better | 80.0 | SRV-02 | first-attempt completions / completed journeys × 100 |
| CJ-KPI-007 | End-to-End Journey Time | Journey | M1 | days | lower_is_better | 7.0 | SRV-11 | success_timestamp - journey_start_timestamp |
| CJ-KPI-008 | Digital Task Completion Rate | Journey | M4 | % | higher_is_better | 70.0 | SRV-10 | digital task successes / valid task starts × 100 |
| CJ-KPI-009 | Citizen Effort Index | Effort | M1 | score | lower_is_better | 30.0 | CIT-06 | Configurable weighted normalised score 0–100 (screens, time, errors, retries, ca |
| CJ-KPI-010 | Repeat Visit Rate | Effort | M6 | % | lower_is_better | 15.0 | — | journeys with >1 office visit / journeys involving office visit × 100 |
| CJ-KPI-011 | Repeat Contact Rate | Effort | M7 | % | lower_is_better | 20.0 | CIT-08 | repeat-contact cases / support cases × 100 |
| CJ-KPI-012 | Retry Rate | Effort | M3 | % | lower_is_better | — | — | journeys with >1 attempt / journeys attempting task × 100 |
| CJ-KPI-013 | Correction Rate | Effort | M4 | % | lower_is_better | — | — | corrected submissions / submitted applications × 100 |
| CJ-KPI-014 | Resubmission Rate | Effort | M4 | % | lower_is_better | — | — | resubmitted journeys / submitted journeys × 100 |
| CJ-KPI-015 | Search Success Rate | Search | M4 | % | higher_is_better | 85.0 | — | successful searches / valid searches × 100 |
| CJ-KPI-016 | Zero-Result Search Rate | Search | M4 | % | lower_is_better | 8.0 | — | zero-result searches / total searches × 100 |
| CJ-KPI-017 | Search Reformulation Rate | Search | M4 | % | lower_is_better | — | — | reformulated search sequences / search sequences × 100 |
| CJ-KPI-018 | Form Completion Rate | Forms | M4 | % | higher_is_better | 78.0 | — | completed forms / form starts × 100 |
| CJ-KPI-019 | Field-Level Error Rate | Forms | M4 | % | lower_is_better | — | — | field validation errors / field interaction attempts × 100 |
| CJ-KPI-020 | Save-and-Resume Rate | Forms | M4 | % | higher_is_better | — | — | saved/resumed form journeys / form starts × 100 |
| CJ-KPI-021 | Authentication Success Rate | Authentication | M4 | % | higher_is_better | 95.0 | — | successful authentication / authentication attempts × 100 |
| CJ-KPI-022 | OTP Failure Rate | Authentication | M4 | % | lower_is_better | 5.0 | — | failed OTP validations / OTP attempts × 100 |
| CJ-KPI-023 | Payment Success Rate | Payment | M5 | % | higher_is_better | 97.0 | — | successful payments / payment attempts × 100 |
| CJ-KPI-024 | Payment Failure Rate | Payment | M5 | % | lower_is_better | 3.0 | CIT-07 | failed payment attempts / payment attempts × 100 |
| CJ-KPI-025 | Payment Retry Rate | Payment | M5 | % | lower_is_better | — | — | payments with >1 attempt / payment journeys × 100 |
| CJ-KPI-026 | Payment Reconciliation Delay | Payment | M5 | hours | lower_is_better | 24.0 | — | confirmation_timestamp - payment_timestamp |
| CJ-KPI-027 | Payment-Induced Abandonment | Payment | M5 | % | lower_is_better | — | — | abandoned-after-payment-failure journeys / failed-payment journeys × 100 |
| CJ-KPI-028 | Appointment Availability Rate | Appointment | M6 | % | higher_is_better | 85.0 | SRV-06 | slot searches with eligible slot / valid slot searches × 100 |
| CJ-KPI-029 | Appointment Lead Time | Appointment | M6 | days | lower_is_better | — | — | appointment_datetime - booking_datetime |
| CJ-KPI-030 | Booking Conversion Rate | Appointment | M6 | % | higher_is_better | — | — | confirmed bookings / slot-search journeys × 100 |
| CJ-KPI-031 | Reschedule Rate | Appointment | M6 | % | lower_is_better | — | — | rescheduled appointments / confirmed appointments × 100 |
| CJ-KPI-032 | Cancellation Rate | Appointment | M6 | % | lower_is_better | — | — | cancelled appointments / confirmed appointments × 100 |
| CJ-KPI-033 | No-Show Rate | Appointment | M6 | % | lower_is_better | 10.0 | SRV-07 | no-shows / confirmed appointments × 100 |
| CJ-KPI-034 | Office Waiting Time | Office | M6 | min | lower_is_better | — | SRV-04 | service_start - check_in |
| CJ-KPI-035 | Office Service Time | Office | M6 | min | lower_is_better | — | — | service_end - service_start |
| CJ-KPI-036 | Office First-Time-Right Rate | Office | M6 | % | higher_is_better | 82.0 | SRV-02 | first-time-right office completions / office journeys × 100 |
| CJ-KPI-037 | Calls per 1,000 Journeys | Support | M7 | per 1k | lower_is_better | — | — | calls linked to service / journeys × 1,000 |
| CJ-KPI-038 | First Contact Resolution | Support | M7 | % | higher_is_better | 70.0 | CIT-08 | first-contact resolutions / eligible support cases × 100 |
| CJ-KPI-039 | Average Handling Time | Support | M7 | min | lower_is_better | — | — | total handle time / handled contacts |
| CJ-KPI-040 | Avoidable Call Rate | Support | M7 | % | lower_is_better | — | — | avoidable classified calls / classified calls × 100 |
| CJ-KPI-041 | Self-Service Resolution Rate | Support | M7 | % | higher_is_better | 60.0 | — | self-service resolutions / self-service attempts × 100 |
| CJ-KPI-042 | Grievance Rate | Grievance | M8 | per 1k | lower_is_better | — | CIT-01 | grievances / completed transactions × 1,000 |
| CJ-KPI-043 | Grievance Resolution Time | Grievance | M8 | days | lower_is_better | — | CIT-02 | closure_timestamp - creation_timestamp |
| CJ-KPI-044 | Grievance Recurrence Rate | Grievance | M8 | % | lower_is_better | — | — | recurring grievance cases / resolved grievance cases × 100 |
| CJ-KPI-045 | Complaint Severity Index | Grievance | M8 | score | lower_is_better | — | — | Weighted score 0–100 (citizens affected, growth, service impact, recurrence, del |
| CJ-KPI-046 | Complaint Spike Index | Grievance | M8 | index | lower_is_better | — | — | Observed complaints vs historical baseline (standardised deviation) |
| CJ-KPI-047 | CSAT | Satisfaction | M9 | % | higher_is_better | 80.0 | CIT-03 | ratings 4 or 5 / valid responses × 100 |
| CJ-KPI-048 | Citizen Effort Survey Score | Satisfaction | M9 | score | lower_is_better | — | — | Mean/median CES; positive/easy share |
| CJ-KPI-049 | Language Demand Share | Language | M10 | % | context | — | — | interactions using language / language-observable interactions × 100 |
| CJ-KPI-050 | Language Switch Rate | Language | M10 | % | higher_is_better | — | — | sessions containing language switch / multilingual-observable sessions × 100 |
| CJ-KPI-051 | Technical Error Rate | Technology | M12 | % | lower_is_better | — | SYS-02 | failed technical requests / total technical requests × 100 |
| CJ-KPI-052 | Error-Induced Abandonment | Technology | M12 | % | lower_is_better | — | — | journeys abandoned after technical error / journeys with technical error × 100 |
| CJ-KPI-053 | Citizen-Weighted Availability | Technology | M12 | % | higher_is_better | 99.5 | — | 1 - affected active journey exposure / total active journey exposure |
| CJ-KPI-054 | Page/API Latency | Technology | M12 | ms | lower_is_better | — | SYS-01 | P50/P75/P90/P95 latency by page, API, service, device, region, release |
| CJ-KPI-055 | Journey Friction Score | Experience | M3 | score | lower_is_better | — | — | Configurable 0–100 composite (abandonment, errors, retries, support, time, dissa |
| CJ-KPI-056 | Experience Opportunity Score | Experience | M13 | score | higher_is_better | — | — | citizen impact × severity × frequency × strategic value ÷ implementation effort |
| CJ-KPI-057 | Citizen Experience Index | Experience | M1 | score | higher_is_better | 75.0 | — | Leadership composite (completion, FTR, effort, CSAT, grievance, repeat contact,  |
| CJ-KPI-058 | Event Coverage | DataQuality | M14 | % | higher_is_better | 95.0 | — | valid instrumented required events / required event catalogue × 100 |
| CJ-KPI-059 | Journey Linking Rate | DataQuality | M14 | % | higher_is_better | 92.0 | — | successfully linked eligible interactions / eligible interactions × 100 |
| CJ-KPI-060 | Missing Event Rate | DataQuality | M14 | % | lower_is_better | — | DQA-07 | missing expected events / expected events × 100 |
| CJ-KPI-061 | Duplicate Event Rate | DataQuality | M14 | % | lower_is_better | — | — | duplicate events / ingested events × 100 |
| CJ-KPI-062 | Classification Confidence | DataQuality | M14 | score | higher_is_better | 85.0 | — | NLP model confidence; precision/recall/F1 where labels exist |
