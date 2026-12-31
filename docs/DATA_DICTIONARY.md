# Data Dictionary (Stage A Additions)

Existing 37 core tables from `0001_initial_schema` remain unchanged. Stage A (`0002_stage_a_analytics_reporting`) adds 4 non-destructive tables:

## `cohorts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER PK | Auto-increment |
| `name` | VARCHAR(150) | Unique cohort display name |
| `code` | VARCHAR(40) | Unique short identifier (indexed) |
| `cycle_id` | INTEGER FK | Nullable ref to `admission_cycles.id` (`SET NULL`) |
| `academic_year` | VARCHAR(20) | e.g. `2026-2027` |
| `target_applications` | INTEGER | Target inquiry/application count |
| `target_enrollments` | INTEGER | Target enrolled seat count |
| `target_yield_pct` | FLOAT | Target enrollment yield percentage |
| `budget_allocation` | NUMERIC(14,2) | Financial aid/recruitment budget |
| `notes` | TEXT | Optional planning notes |

## `enrollment_forecasts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER PK | Auto-increment |
| `program_id` | INTEGER FK | Nullable ref to `programs.id` (`SET NULL`) |
| `cycle_id` | INTEGER FK | Nullable ref to `admission_cycles.id` (`SET NULL`) |
| `created_by_id` | INTEGER FK | Ref to `users.id` (`SET NULL`) |
| `name` | VARCHAR(180) | Scenario/forecast label |
| `model_name` | VARCHAR(120) | Method identifier (advisory) |
| `projected_applications` | INTEGER | Modeled applications |
| `projected_accepted` | INTEGER | Modeled offers |
| `projected_enrolled` | INTEGER | Modeled enrolled headcount |
| `projected_yield_pct` | FLOAT | Modeled yield % |
| `projected_gross_tuition` | NUMERIC(14,2) | Gross tuition revenue estimate |
| `projected_aid_cost` | NUMERIC(14,2) | Scholarship/aid cost estimate |
| `projected_net_tuition` | NUMERIC(14,2) | Net revenue after aid |
| `assumptions` | JSON | Input assumptions & explanations |

## `saved_reports`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER PK | Auto-increment |
| `owner_id` | INTEGER FK | Ref to `users.id` (`CASCADE`) |
| `name` | VARCHAR(180) | Saved report title |
| `report_type` | VARCHAR(64) | `EXECUTIVE`, `OPERATIONAL`, `FUNNEL`, `COHORT`, `FINANCIAL`, `RECRUITMENT` |
| `filters` | JSON | Stored filter/view configuration |
| `is_shared` | BOOLEAN | Visible to authorized institutional staff |
| `last_run_at` | TIMESTAMPTZ | Last execution/export timestamp |

## `report_schedules`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER PK | Auto-increment |
| `saved_report_id` | INTEGER FK | Ref to `saved_reports.id` (`CASCADE`) |
| `created_by_id` | INTEGER FK | Ref to `users.id` (`SET NULL`) |
| `frequency` | VARCHAR(32) | `DAILY`, `WEEKLY`, `MONTHLY` |
| `export_format` | VARCHAR(16) | `CSV`, `EXCEL`, `PDF` |
| `recipients` | JSON | List of authorized recipient emails |
| `is_active` | BOOLEAN | Active toggle |
| `next_run_at` | TIMESTAMPTZ | Computed next run timestamp |
| `last_status` | VARCHAR(32) | `SCHEDULED`, `SENT`, `FAILED` |
