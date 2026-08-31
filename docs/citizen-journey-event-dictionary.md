# Citizen Journey Event Dictionary

Governed event catalogue for `cj_journey_events`. All events map to one of 12 journey stages.

| Event | Stage | Required |
|-------|-------|----------|
| `journey_started` | Information Discovery | yes |
| `content_viewed` | Information Discovery | |
| `search_submitted` | Information Discovery | |
| `search_result_clicked` | Information Discovery | |
| `service_selected` | Service Selection | yes |
| `document_resubmitted` | Preparation | |
| `authentication_started` | Authentication | |
| `authentication_succeeded` | Authentication | |
| `authentication_failed` | Authentication | |
| `otp_failed` | Authentication | |
| `form_started` | Application / Forms | yes |
| `form_field_error` | Application / Forms | |
| `form_saved` | Application / Forms | |
| `form_resumed` | Application / Forms | |
| `form_submitted` | Application / Forms | |
| `application_corrected` | Application / Forms | |
| `technical_error` | Application / Forms | |
| `payment_started` | Payment | |
| `payment_succeeded` | Payment | |
| `payment_failed` | Payment | |
| `payment_reconciled` | Payment | |
| `appointment_search` | Appointment | |
| `appointment_booked` | Appointment | |
| `appointment_rescheduled` | Appointment | |
| `appointment_cancelled` | Appointment | |
| `appointment_no_show` | Appointment | |
| `office_check_in` | Office Visit | |
| `office_service_started` | Office Visit | |
| `office_service_completed` | Office Visit | |
| `registration_completed` | Registration Completion | yes |
| `document_search` | Search / Download | |
| `document_downloaded` | Search / Download | |
| `support_contact_started` | Support / Grievance | |
| `support_contact_resolved` | Support / Grievance | |
| `grievance_created` | Support / Grievance | |
| `grievance_resolved` | Support / Grievance | |
| `feedback_submitted` | Resolution / Feedback | |
| `journey_completed` | Resolution / Feedback | |
| `journey_abandoned` | Resolution / Feedback | |

**Validation:** `validate_event(doc)` returns errors for missing keys or unknown `event_name`.

**Source of truth in code:** `backend/cj_journey_mart.py` → `EVENT_CATALOGUE`.

**API:** `GET /api/citizen-journey/events/catalogue`
