# Implementation Plan — F-007 Grades: recording, publishing, GPA, progress chart

- **Status:** In Progress (T1–T3 delivered; T4–T6 outstanding)
- **Related SPEC:** [`SPEC.md`](./SPEC.md)
- **Related ADRs:** [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Backlog:** `F-007` in `Task-List.md`

## 1. Implementation approach

A grade is a stored fact (`score`, `max_score`, `weight`, `term`, `assessment_on`) attached to an **enrolment** row (which carries the class) and a **subject**. The teacher's authority comes from the teaching assignment for that class and subject; the request supplies a course id and a student id, and neither is trusted as scope. Recording is an upsert keyed on `(student, subject, title)` so a correction updates the same fact and the audit row preserves the previous value.

Percentages are derived, never stored, so weighted GPA (deferred) can be computed from the same facts without a migration.

## 2. Ordered tasks

### T1 — Columns and migration (delivered)

- **Files:** `alembic/versions/0003_learning_content.py`, `app/models/school.py`.
- **Test first:** recording a grade with a title and weight round-trips; `published_at` may be null.
- **Implementation:** add `title`, `weight` (server default 1), `assessment_on`, `recorded_by`, nullable `published_at`, indexes; reversible downgrade.
- **Evidence:** migration applied up → down → up on a copy of `dev.db`.

### T2 — Recording service with audit (delivered)

- **Files:** `app/services/teaching_service.py`, `app/schemas/teaching.py`.
- **Test first:** `tests/test_teaching.py` — create then update keeps the same id; two audit rows with `previous` `null` → `17.5`; value above scale `422`; foreign student `404`.
- **Implementation:** resolve the course through the teacher's id, verify `enrolment.class_id == course.class_id`, upsert by `(student, subject, title)`, write `grade.recorded` with `previous`, `value`, `scale`, `weight`, `published`.
- **Refactor:** validation lives in the Pydantic model (`model_validator`), so no route-level arithmetic.

### T3 — Published-only reads (delivered)

- **Files:** `app/services/dashboard_service.py`.
- **Test first:** `test_dashboard_hides_unpublished_content` — a draft grade leaves `progress` empty and `average` null.
- **Implementation:** `published_at IS NOT NULL` on every grade aggregate and list.
- **Known gap:** the average is unweighted (each grade counts once); weighted GPA is T4.

### T4 — Weighted GPA (outstanding)

- **Files:** new `app/domain/grades.py` (pure functions), `app/services/dashboard_service.py`, `app/schemas/dashboard.py`.
- **Test first:** unit tests with hand-computed expectations — weights `1, 2, 3` on `18, 12, 20` out of 20 produce the weighted mean, not the arithmetic mean; a subject with only drafts is excluded, not zero; percentages are computed from raw values before rounding.
- **Implementation:** `weighted_average(rows) -> Decimal | None` using `sum(score/scale * weight) / sum(weight)`; expose both `average` and `gpa` (0–20, two decimals).
- **Refactor:** dashboard stops computing percentages inline.

### T5 — Grade list and progress endpoint (outstanding)

- **Files:** `app/api/v1/grades.py`, `app/services/grade_service.py`, `app/schemas/grades.py`.
- **Test first:** student sees own published grades only; parent sees linked child only; teacher sees own drafts; foreign id `404`; pagination ordered by `assessment_on, recorded_at`; progress series ordered by term then assessment date.
- **Implementation:** one query per payload joining `grades → enrolments → classes/subjects` scoped by relationship; progress groups by subject and term using school-calendar boundaries from `app/core/time.py`.

### T6 — Frontend (outstanding)

- **Files:** `apps/web/src/modules/grades/**`, `apps/web/src/views/dashboards/**`, `apps/web/src/shared/i18n/fa.ts`.
- **Test first:** grade table renders loading/empty/loaded/error; the chart shows one line per subject; a draft never appears.
- **Implementation:** table + simple SVG line chart (no new dependency), Persian numerals and RTL labels from `fa.ts`.

## 3. Database and migration plan

- Delivered columns are in `0003_learning_content`; `0004_people_structure` repoints `grades.student_id` to `enrolments.id`.
- No backfill for averages: they are computed at read time.
- T4 adds no schema; T5 may add an index on `(student_id, subject_id, assessment_on)` if query plans require it.
- Deletion (deferred) is soft (`deleted_at`) so audit and history survive; one later migration adds the column.

## 4. API and frontend plan

| Method | Path | State |
|---|---|---|
| POST | `/api/v1/grades` | delivered |
| GET | `/api/v1/grades/students/{id}` | T5 |
| GET | `/api/v1/grades/progress/{id}` | T5 |
| GET | `/api/v1/grades/me` | T5 |
| DELETE | `/api/v1/grades/{id}` | deferred (soft delete, audited) |

## 5. Test plan

| Layer | Coverage |
|---|---|
| Unit | weighted GPA, percentage rounding, term boundaries (T4) |
| API/contract | delivered: 201, 403, 404 course/student, 422 above scale, audit previous/new |
| Security | foreign student equals unknown student; drafts invisible to families |
| Frontend | table/chart states, i18n keys (T6) |
| PostgreSQL | `Numeric(4,2)` aggregation precision |

## 6. Observability and operations

- Audit action `grade.recorded` with ids and numbers only; T5 adds `grade.deleted`.
- Grade values must never reach application logs; the audit table is the reviewable trail.
- Operators can verify a change with one query on `audit_log` filtered by `action = 'grade.recorded'`.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Unweighted average presented as GPA | Misleading progress | Label the current figure «میانگین» until T4 lands; `gpa` field only after T4 |
| Draft leaked to a parent | Trust and privacy breach | Every read filters `published_at`; dashboard test asserts it |
| Re-recording creates a duplicate row | Inflated average | Upsert on `(student, subject, title)` inside the service |
| Floating-point drift in weights | Off-by-one hundredths | Compute with `Decimal`, round only for display |

## 8. Rollout and rollback

Delivered with `feat/f003-spec-and-teaching-writes`. Rollback: revert the branch and `alembic downgrade 0002_school_structure` on a local copy; the downgrade stamps unpublished rows, documented in `0003`.

## 9. Completion checklist

- [x] Recording acceptance criteria pass.
- [x] Audit trail verified with two recordings of one assessment.
- [x] Migration tested up/down/up.
- [x] `ruff` / `mypy` clean.
- [ ] Weighted GPA (T4), list/progress endpoints (T5), UI (T6).
- [ ] `Task-List.md` moved to `Done`.
