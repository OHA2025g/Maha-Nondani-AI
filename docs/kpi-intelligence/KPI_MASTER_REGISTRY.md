# KPI master registry

Generated from `METRIC_CATALOG` + `EXTRA_CATALOG` (`pdf-dict-v1`). Do not hand-edit IDs; change `backend/metrics.py` or `backend/metric_registry.py`.

| ID | Name | Family | Domain | Module | Unit | Certified | Experimental | Formula |
|----|------|--------|--------|--------|------|-----------|--------------|---------|
| AREA-04 | Micro-markets Active | ASR | AREA | asr | ratio | sandbox | False | Count(active micro-markets) |
| CAP-01 | Counter Throughput | CAP | CAP | office | per hr | certified | False | completions / counter-hour |
| CAP-02 | Utilisation | CAP | CAP | office | % | certified | False | busy_time / available * 100 |
| CAP-03 | Staffing Gap | CAP | CAP | office | FTE | certified | False | required - available FTEs |
| CAP-04 | Demand Forecast | CAP | CAP | office | count | certified | False | predicted arrivals next day |
| CAP-05 | Backlog Burn-down | CAP | CAP | office | days | certified | False | projected days to clear |
| CAP-06 | Peak Load Index | CAP | CAP | office | index | certified | False | peak_hour / avg_hour |
| CAP-07 | Office Score | CAP | CAP | office | score | certified | False | composite scorecard 0-100 |
| CAP-08 | Cost to Serve | CAP | CAP | office | ₹ | certified | False | cost / registration |
| CAP-09 | Registrations per Officer | CAP | CAP | office | count | sandbox | False | completed / distinct officer |
| CIT-01 | Grievances Open | CIT | CIT | citizen | count | certified | False | Count(open grievances) |
| CIT-02 | Grievance SLA | CIT | CIT | citizen | % | certified | False | within_sla / total * 100 |
| CIT-03 | CSAT | CIT | CIT | citizen | score | certified | False | Avg(csat_score) |
| CIT-04 | NPS | CIT | CIT | citizen | score | certified | False | promoters - detractors |
| CIT-05 | Abandonment Rate | CIT | CIT | citizen | % | certified | False | abandons / starts * 100 |
| CIT-06 | Appointment Friction | CIT | CIT | citizen | % | certified | False | reschedule+fail / booked * 100 |
| CIT-07 | Payment Failure Rate | CIT | CIT | citizen | % | certified | False | pay_fail / pay_attempts * 100 |
| CIT-08 | First Contact Resolution | CIT | CIT | citizen | % | certified | False | FCR / contacts * 100 |
| DQA-01 | Completeness | DQA | DQA | executive | % | certified | False | mandatory fields present % |
| DQA-02 | Timeliness | DQA | DQA | executive | % | certified | False | records within freshness SLA % |
| DQA-03 | Certification Rate | DQA | DQA | executive | % | certified | False | certified aggregates / published % |
| DQA-04 | Duplicate Rate | DQA | DQA | executive | % | certified | False | duplicate groups / records % |
| DQA-05 | Schema Validity | DQA | DQA | executive | % | certified | False | schema-valid records % |
| DQA-06 | Lineage Coverage | DQA | DQA | executive | % | certified | False | entities with lineage % |
| DQA-07 | Missing / Incorrect % | DQA | DQA | executive | % | sandbox | False | records with missing fields / total * 100 |
| NW-01 | Active Networks | NW | NW | executive | count | sandbox | False | Count(open networks) |
| NW-02 | High-Risk Networks | NW | NW | executive | count | sandbox | False | Count(risk>=high) |
| NW-03 | Entities Watched | NW | NW | executive | count | sandbox | False | Count(watchlist) |
| NW-04 | New Edges (7d) | NW | NW | executive | count | sandbox | False | Count(new edges 7d) |
| NW-05 | Shared-ID Clusters | NW | NW | executive | count | sandbox | False | Count(shared id clusters) |
| NW-06 | Round-Trip Flags | NW | NW | executive | count | sandbox | False | Count(cyclical patterns) |
| NW-07 | Value at Risk | NW | NW | executive | ₹ Cr | sandbox | False | Sum(network VaR) |
| NW-08 | Referrals Open | NW | NW | executive | count | sandbox | False | Count(open referrals) |
| NW-09 | Prosecution Active | NW | NW | executive | count | certified | False | Count(prosecution) |
| NW-10 | UV-Linked Networks | NW | NW | executive | count | sandbox | False | Count(networks with UV) |
| PAY-01 | Challans Generated | PAY | PAY | executive | count | certified | False | Count(challans) |
| PAY-02 | Defacement Match Rate | PAY | PAY | executive | % | certified | False | matched / challans * 100 |
| PAY-03 | Unreconciled Amount | PAY | PAY | executive | ₹ Cr | certified | False | Sum(unmatched) |
| PAY-04 | Bank Receipts | PAY | PAY | executive | ₹ Cr | sandbox | False | Sum(bank_received) |
| PAY-05 | 3-Way Recon Gap | PAY | PAY | executive | ₹ Cr | sandbox | False | challan - bank - unmatched deface |
| PAY-06 | Challan Amount | PAY | PAY | executive | ₹ Cr | sandbox | True | _cr(challan) |
| PEAK-01 | Seasonal Peak Index | PEAK | PEAK | executive | index | sandbox | True | peak_month_volume / avg_month_volume |
| PEER-03 | Peer Coverage | ASR | PEER | asr | ratio | sandbox | False | valid_peer_groups / properties |
| PEN-01 | Pendency | PEN | PEN | executive | count | certified | False | Count(open pendency items) |
| PEN-02 | Pendency >7d | PEN | PEN | executive | count | certified | False | Count(open and age>7) |
| PEN-03 | Pendency >30d | PEN | PEN | executive | count | certified | False | Count(open and age>30) |
| PEN-04 | Avg Age (days) | PEN | PEN | executive | days | certified | False | Avg(age_days) open items |
| PEN-05 | Breach Forecast | PEN | PEN | executive | count | certified | False | Count(forecast to breach SLA) |
| PEN-06 | Escalations Open | PEN | PEN | executive | count | certified | False | Count(escalated open) |
| PEN-07 | Refund Pendency | PEN | PEN | refund | count | certified | False | Count(open refund cases) |
| PEN-08 | Refund Ageing 90+ | PEN | PEN | refund | count | certified | False | Count(refund age>=90) |
| PEN-09 | Adjudication Queue | PEN | PEN | refund | count | certified | False | Count(open adjudication) |
| PEN-10 | SLA Breach Rate | PEN | PEN | executive | % | certified | False | breached / due * 100 |
| REG-01 | Registrations | REG | REG | executive | count | certified | False | Count(completed registrations) |
| REG-02 | Registration Value | REG | REG | executive | ₹ Cr | certified | False | Sum(consideration) |
| REG-03 | Avg Consideration | REG | REG | executive | ₹ L | certified | False | REG-02/REG-01 |
| REG-04 | Instrument Mix Top | REG | REG | executive | % | certified | False | Share of top instrument family |
| REG-05 | Urban Share | REG | REG | executive | % | certified | False | urban_regs / total * 100 |
| REG-06 | Rural Share | REG | REG | executive | % | certified | False | rural_regs / total * 100 |
| REG-07 | Property-Use Diversity | REG | REG | executive | index | certified | False | Entropy of property_use classes |
| REG-08 | Online Starts | REG | REG | executive | count | certified | False | Count(online journey starts) |
| REG-09 | Online Completions | REG | REG | executive | count | certified | False | Count(online completions) |
| REG-10 | Market Density Index | REG | REG | executive | index | certified | False | regs per 1000 population (proxy) |
| REG-11 | Registrations Over Time | REG | REG | executive | count | sandbox | False | Count(completed) by month |
| REG-12 | Joint Ownership Share | REG | REG | executive | % | sandbox | False | joint / completed * 100 |
| REG-13 | Women's Name Share | REG | REG | executive | % | sandbox | False | woman_owner / completed * 100 |
| REG-14 | Mutation Completion | REG | REG | executive | % | sandbox | False | mutated / completed * 100 |
| REG-15 | Rejection Rate | REG | REG | executive | % | sandbox | False | rejected / (completed+rejected) * 100 |
| REG-16 | Registration Density | REG | REG | executive | per 1k | sandbox | False | regs / population_proxy * 1000 |
| REG-17 | High-Value Count | REG | REG | executive | count | sandbox | False | Count(consideration >= 1 Cr) |
| REG-18 | High-Value Consideration | REG | REG | executive | ₹ Cr | sandbox | False | Sum(consideration) high-value |
| REV-01 | Gross Stamp Duty | REV | REV | executive | ₹ Cr | certified | False | Sum(stamp_duty) FY |
| REV-02 | Registration Fees | REV | REV | executive | ₹ Cr | certified | False | Sum(registration_fee) FY |
| REV-03 | Other Levies | REV | REV | executive | ₹ Cr | certified | False | Sum(other_levies) FY |
| REV-04 | Refunds Paid | REV | REV | executive | ₹ Cr | certified | False | Sum(refunds_paid) FY |
| REV-05 | Gross Collections | REV | REV | executive | ₹ Cr | certified | False | REV-01+REV-02+REV-03 |
| REV-06 | Net Revenue (YTD) | REV | REV | executive | ₹ Cr | certified | False | Gross - refunds_paid |
| REV-07 | Prior Year Net | REV | REV | executive | ₹ Cr | certified | False | Net revenue prior FY |
| REV-08 | Target Achievement | REV | REV | executive | % | certified | False | net_revenue / annual_target * 100 |
| REV-09 | Target Gap | REV | REV | executive | ₹ Cr | certified | False | annual_target - net_revenue |
| REV-10 | Run-Rate Projection | REV | REV | executive | ₹ Cr | certified | False | monthly_pace * 12 |
| REV-11 | YoY Growth | REV | REV | executive | % | certified | False | (net - prior_net) / prior_net * 100 |
| REV-12 | Working-Day Pace | REV | REV | executive | ₹ Cr/day | certified | False | net / working_days_elapsed |
| REV-13 | Component Mix Share | REV | REV | executive | % | certified | False | stamp_duty / gross * 100 |
| RSK-01 | Suspected UV Count | RSK | RSK | risk | count | sandbox | False | Count(UV flags) |
| RSK-02 | Suspected UV Exposure | RSK | RSK | risk | ₹ Cr | sandbox | False | Sum(indicative_exposure) |
| RSK-03 | Risk Index | RSK | RSK | risk | index | sandbox | False | Weighted composite risk |
| RSK-04 | High-Risk Cases | RSK | RSK | risk | count | sandbox | False | Count(score>=80) |
| RSK-05 | Precision (High-Risk) | RSK | RSK | risk | % | sandbox | False | confirmed / reviewed high-risk |
| RSK-06 | Confirmed Leakage | RSK | RSK | risk | count | certified | False | Count(confirmed) |
| RSK-07 | Recovery Raised | RSK | RSK | risk | ₹ Cr | certified | False | Sum(demand_raised) |
| RSK-08 | False-Positive Rate | RSK | RSK | risk | % | sandbox | False | cleared / reviewed |
| RSK-09 | Avg Review Days | RSK | RSK | risk | days | certified | False | Avg(review_cycle_days) |
| RSK-10 | Recovery Collected | RSK | RSK | risk | ₹ Cr | certified | False | Sum(collected) |
| RSK-11 | Outstanding Recovery | RSK | RSK | risk | ₹ Cr | certified | False | raised - collected - held |
| RSK-12 | Audit Objections Outstanding | RSK | RSK | risk | count | sandbox | False | Count(audit_open) |
| RSK-13 | Duty Deficiency Cases | RSK | RSK | risk | count | sandbox | False | Count(deficiency) |
| RSK-14 | Litigation / Encumbrance | RSK | RSK | risk | count | sandbox | False | Count(litigation) |
| RSK-15 | Inspection Extra Revenue | RSK | RSK | risk | ₹ Cr | sandbox | False | Sum(inspection_extra_cr) |
| SRO-GROWTH | Top SRO Growth | SRO | SRO | executive | % | sandbox | True | (current_fy - prior_fy) / prior_fy by SRO |
| SRO-LOW | Low-performing SRO Achievement | SRO | SRO | executive | % | sandbox | True | net / target * 100 (lowest offices) |
| SRO-REV | Top SRO Revenue | SRO | SRO | executive | ₹ Cr | sandbox | True | Rank(Sum(stamp_duty+fee+cess) by SRO) |
| SRV-01 | Services Completed | SRV | SRV | office | count | certified | False | Count(completed services) |
| SRV-02 | First-Time-Right | SRV | SRV | office | % | certified | False | FTR completions / total * 100 |
| SRV-03 | SLA Compliance | SRV | SRV | executive | % | certified | False | within_sla / total * 100 |
| SRV-04 | Median Wait (min) | SRV | SRV | office | min | certified | False | Median(queue_wait_minutes) |
| SRV-05 | P90 Wait (min) | SRV | SRV | office | min | certified | False | P90(queue_wait_minutes) |
| SRV-06 | Appointment Utilisation | SRV | SRV | office | % | certified | False | used_slots / offered_slots * 100 |
| SRV-07 | No-Show Rate | SRV | SRV | office | % | certified | False | no_shows / booked * 100 |
| SRV-08 | Digital Channel Share | SRV | SRV | office | % | certified | False | digital_services / total * 100 |
| SRV-09 | Rework Rate | SRV | SRV | office | % | certified | False | rework / completions * 100 |
| SRV-10 | Online Share | SRV | SRV | citizen | % | certified | False | online_registrations / total * 100 |
| SRV-11 | Avg Completion Time | SRV | SRV | citizen | hours | sandbox | False | Avg(completion_hours) completed |
| SYS-01 | System Availability | SYS | SYS | executive | % | certified | False | Uptime core services |
| SYS-02 | API Error Rate | SYS | SYS | executive | % | certified | False | 5xx / requests * 100 |
| SYS-03 | MTTD (min) | SYS | SYS | executive | min | certified | False | Mean time to detect |
| SYS-04 | MTTR (min) | SYS | SYS | executive | min | certified | False | Mean time to restore |
| SYS-05 | Incidents Open | SYS | SYS | executive | count | certified | False | Count(open incidents) |
| SYS-06 | Dep Health Score | SYS | SYS | executive | % | certified | False | Avg(dependency health) |
| ZONE-02 | Zones with Evidence | ASR | ZONE | asr | ratio | sandbox | False | zones_with_comps / zones |
