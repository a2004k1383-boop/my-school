# Feature Specification — F-007 Grades: recording, publishing, GPA, progress chart

- **Status:** Review (recording + audit implemented; weighted GPA, progress endpoint and UI outstanding)
- **Owner:** Project maintainer (student)
- **Related backlog item:** `F-007` in `Task-List.md`
- **Related ADRs:** [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Related requirements:** `FR-GRD-001` … `FR-GRD-007` in `docs/SRS.md` §4.5

## 1. Problem and objective

Grades arrive as verbal reports or private messages, so parents cannot follow progress and teachers cannot show that a mark was changed. F-007 gives a teacher a validated recording path with an audit trail, and gives each student and linked parent a read model of published grades and subject progress.

**Objective:** a teacher records a grade for one student in a taught class and subject with value, scale, weight and assessment date; invalid values are rejected; every change is audited with the previous and new value; only published grades are visible to families.

## 2. Actors and permissions

| Actor | Can | Cannot |
|---|---|---|
| Teacher | Record or update a grade for a student in a class/subject they teach; see their own drafts | Grade a student outside the class; grade a subject they do not teach; delete audit history |
| Student | Read own published grades and subject progress | Read drafts; read another student's grades |
| Parent | Read each linked child's published grades and progress | Read drafts; read an unlinked child |
| Anonymous | — | Any endpoint (`401`) |

## 3. User journeys

**J1 — Teacher records a mark.** The teacher of «ریاضی» in 9-A records «آزمون فصل ۱», value `17.5`, scale `20`, weight `2`, published. A second call with `19` updates the same row; the audit keeps `previous = 17.5`, `value = 19`.

**J2 — Student sees progress.** The dashboard shows the published grades newest first, a per-subject percentage, and an average out of 20.

**J3 — Parent sees their child.** The parent dashboard shows the same figures for a linked child only.

**Failure paths.** Value above scale → `422 validation_error`. Student outside the taught class → `404 student_not_found`. Course outside scope → `404 course_not_found`. Parent write → `403 forbidden`.

## 4. Scope

### In scope (this iteration — implemented)

- `POST /api/v1/grades` — create or update on `(student, subject, title)`.
- Validation: `0 ≤ value ≤ scale`, `scale ∈ (0, 100]`, `weight ∈ (0, 10]`.
- Draft/published state via `published_at`; drafts hidden from dashboard reads.
- `audit_log` row `grade.recorded` with `previous`, `value`, `scale`, `weight`, publish flag.
- Dashboard reads: average out of 20, per-subject progress, newest six grades.

### Out of scope (deferred, tracked here)

- Weighted GPA and weighted subject aggregates from stored weights (FR-GRD-005).
- Progress chart endpoint across the active academic year with term boundaries (FR-GRD-006).
- Grade list endpoint with pagination and filters; delete with audit.
- Teacher "drafts to publish" list and bulk publish.
- Vue grade table/chart components.

## 5. Functional requirements

| ID | Requirement | State |
|---|---|---|
| FR-GRD-001 | A teacher **shall** record a grade with title, value, scale, weight and assessment date for a taught class/subject. | Implemented |
| FR-GRD-002 | Only `0 ≤ value ≤ scale`, `scale > 0`, `weight > 0` **shall** be accepted; anything else is `422`. | Implemented (`scale ≤ 100`, `weight ≤ 10`) |
| FR-GRD-003 | Drafts **shall** be visible only to the recording teacher; published grades to the student and linked parents. | Implemented (dashboard) |
| FR-GRD-004 | Every creation, change and deletion **shall** be audited with actor, timestamp, previous and new value. | Creation/change implemented; delete outstanding |
| FR-GRD-005 | Averages and GPA **shall** be computed from stored values and weights, never display values. | Average yes (unweighted); weighted GPA outstanding |
| FR-GRD-006 | A progress chart **shall** be available per subject across the active year with school-calendar terms. | Partly (per-subject percent in dashboard); chart endpoint outstanding |
| FR-GRD-007 | Only permitted grades **shall** be returned: own, linked children, or recorded by the caller. | Implemented for dashboard reads |

## 6. Business rules and invariants

- **BR-1** The stored fact is `score`, `max_score`, `weight`, `term`, `assessment_on`; percentages are derived, never stored.
- **BR-2** One row per `(student, subject, title)`; recording the same assessment again updates it and audits the previous value.
- **BR-3** Publishing is monotonic: recording with `publish: true` sets `published_at`; recording a draft never un-publishes an already published grade.
- **BR-4** A grade's subject comes from the taught course, not from the request.
- **BR-5** The student must be enrolled in the course's class; the id is not trusted as proof of scope.
- **BR-6** Deletion (deferred) must be audited and must not remove prior audit rows.

## 7. UX/API behavior

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| POST | `/api/v1/grades` | teacher of the course | `201 GradeRead` | 401, 403 `forbidden`, 404 `course_not_found` / `student_not_found`, 422 `validation_error` |

```
GradeCreate = { course_id, student_id, title, value, scale, weight, term="term-1",
                assessed_on?: date, publish: bool=false }
GradeRead   = { id, student_id, subject_id, title|null, score, max_score, weight,
                term, assessment_on|null, recorded_at, published_at|null }
```

Deferred: `GET /api/v1/grades/me`, `GET /api/v1/grades/students/{id}`, `GET /api/v1/grades/progress/{student_id}`, `DELETE /api/v1/grades/{id}`.

## 8. Data impact

- `grades` gained `title`, `weight` (default 1), `assessment_on`, `recorded_by`, nullable `published_at` with indexes in `0003_learning_content`.
- `grades.student_id` references `enrolments.id` after `0004_people_structure` (the enrolment row, which carries the class).
- Deferred: no new columns for weighted GPA (weights already stored); the progress endpoint aggregates existing rows.

## 9. Security and privacy

- Grades are the most sensitive child-scoped data: scope is enforced in SQL on every read and write; drafts never leave the teacher.
- Audit metadata holds ids and numbers only, never names.
- Logs must not contain scores; error messages never echo a grade value.
- Parents see only linked children, students only themselves; a foreign id is `404`, indistinguishable from unknown.

## 10. Edge cases

- **Value exactly at scale** (`20/20`) is valid.
- **Re-recording with `publish: false`** leaves an already published grade published.
- **Student moved classes:** the old grade stays attached to the old enrolment row; the new class's teacher cannot see it.
- **Weighted average of a subject with no published grade:** treated as absent, not zero.
- **Assessment date in the future:** allowed (scheduled assessment), validated only as a date.
- **Rounding:** percentages round to one decimal for display; GPA is computed from raw values.

## 11. Acceptance criteria

1. **Given** a teacher of course A and an enrolled student, **when** they record `17.5/20`, **then** `201`, `score = 17.5`, `published_at = null` for a draft.
2. **Given** the same assessment, **when** recorded again with `19`, **then** the same row id is updated and two audit rows exist with `previous` `null` then `17.5`.
3. **Given** a value above the scale, **when** recorded, **then** `422 validation_error`.
4. **Given** a student in another class, **when** graded through course A, **then** `404 student_not_found`.
5. **Given** a draft grade, **when** the student loads the dashboard, **then** average and progress exclude it.
6. **Given** a published grade, **when** the student loads the dashboard, **then** the subject appears in progress with the correct percentage.

## 12. Test strategy

- Delivered in `tests/test_teaching.py`: create/update, audit previous/new, `422` above scale, `404` outside class, draft hidden from dashboard.
- Deferred: weighted GPA unit tests (known weights → exact average), progress endpoint ordering and term boundaries, delete audit, pagination.
- PostgreSQL: numeric precision behaviour of `Numeric(4, 2)` under aggregation.

## 13. Dependencies and open questions

- **Depends on:** F-002, F-003 (class scope and enrolment ids).
- **Open:** Which GPA scale should the UI show (0–20 with two decimals, or 0–4)? Current answer: 0–20 out of stored values; a 0–4 conversion, if needed, is presentation only.

## 14. Definition of Ready

- [x] `Task-List.md` entry exists (F-007).
- [x] SRS requirements `FR-GRD-001` … `007` exist and are testable.
- [x] Recording path, validation and audit implemented with tests.
- [ ] Weighted GPA, progress endpoint and UI scheduled.
- [x] `PLAN.md` covers delivered and remaining work.
