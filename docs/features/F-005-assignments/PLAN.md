# Implementation Plan — F-005 Assignments: create, publish, due dates, completion state

- **Status:** In Progress (T1–T3 delivered; T4–T7 outstanding)
- **Related SPEC:** [`SPEC.md`](./SPEC.md)
- **Related ADRs:** [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Backlog:** `F-005` in `Task-List.md`

## 1. Implementation approach

Assignments belong to a **teaching assignment** (class + subject + teacher), not to a client-supplied class. The write path lives in `app/services/teaching_service.py` so route handlers stay HTTP-only, and the scope check (`teaching_assignments.teacher_user_id == caller.id`) is a single SQL predicate. Time conversion is delegated to `app/core/time.py::end_of_local_day`, the only place that knows about the school timezone (ADR-0004).

Drafts are represented by `assignments.published_at IS NULL`; there is no separate state column, so publish is a single idempotent update.

## 2. Ordered tasks

### T1 — Data model and migration (delivered)

- **Files:** `alembic/versions/0003_learning_content.py`, `app/models/school.py`.
- **Test first:** assignment rows created before the migration keep their publish instant; the column becomes nullable.
- **Implementation:** add `description`, make `published_at` nullable, add its index, reversible downgrade.
- **Evidence:** migration applied up → down → up on a copy of `dev.db`; `pytest` covers creation and publish.

### T2 — Write service and schemas (delivered)

- **Files:** `app/schemas/teaching.py`, `app/services/teaching_service.py`.
- **Test first:** `tests/test_teaching.py` — `201` for a taught course, `403` for another role, `404` for another teacher's course, `422` for a past due day.
- **Implementation:** `create_assignment` resolves the course through the teacher's own id, converts the local day, rejects the past, writes an audit row, then commits. `publish_assignment` joins through the course so only the author can publish.
- **Refactor:** the audit writer is a private helper reused by announcements and grades.

### T3 — HTTP endpoints (delivered)

- **Files:** `app/api/v1/teaching.py`, `app/api/v1/router.py`.
- **Implementation:** `POST /assignments` (`201`), `POST /assignments/{id}/publish` (`200`), both returning `AssignmentRead`.
- **Evidence:** all five assignment tests green; the OpenAPI schema exposes both paths.

### T4 — List endpoint and computed state (outstanding)

- **Files:** `app/api/v1/teaching.py`, `app/services/teaching_service.py`, `app/schemas/teaching.py`.
- **Test first:** pagination (`limit`/`offset` or cursor), deterministic order by `due_at`, state computed in `Asia/Tehran` (`upcoming`, `due_today`, `overdue`), drafts excluded for students/parents, `403` for an unauthenticated caller.
- **Implementation:** one query joining `assignments → teaching_assignments → enrolments` filtered by the caller's scope; state is derived in Python from `utc_now()` and `local_today()`.
- **Refactor:** share the state helper with the dashboard so both render identical labels.

### T5 — Edit, delete, and audit (outstanding)

- **Files:** `app/api/v1/teaching.py`, `app/services/teaching_service.py`.
- **Test first:** author-only edit (`PATCH`), author-only soft delete, `404` for a foreign id, audit rows `assignment.updated` / `assignment.deleted` with previous values.
- **Implementation:** soft delete (`deleted_at`) so submissions and audit history survive; published items disappear from student reads.

### T6 — Student completion state (outstanding)

- **Files:** `app/services/teaching_service.py`, `app/api/v1/teaching.py`, `app/schemas/teaching.py`.
- **Test first:** idempotent `PUT /assignments/{id}/completion` (`complete: true|false`), student-only, own class only, parent read-only, audited when a teacher overrides.
- **Implementation:** upsert `submissions` on `(assignment_id, student_id)`; keep `status` valid per the existing check constraint.

### T7 — Frontend and docs (outstanding)

- **Files:** `apps/web/src/modules/assignments/**`, `apps/web/src/shared/i18n/fa.ts`, dashboard views.
- **Implementation:** teacher authoring form with draft/publish, student list with state badges and completion toggle, parent list per child. All copy from `fa.ts`.
- **Docs:** `Task-List.md`, `README.md` endpoint table, `CHANGELOG.md`.

## 3. Database and migration plan

- `0003_learning_content` is additive except for the `published_at` nullability change; SQLite uses `batch_alter_table`.
- Downgrade restores `NOT NULL` by stamping unpublished rows with `CURRENT_TIMESTAMP` (original draft instant is not recoverable — local-only path).
- `assignments.course_id` references `teaching_assignments.id` after F-003's `0004`; FK is `ON DELETE CASCADE`.
- T5 adds `deleted_at` and an index in a later migration (`0006_*`), never in `0004`.

## 4. API and frontend plan

| Method | Path | State |
|---|---|---|
| POST | `/api/v1/assignments` | delivered |
| POST | `/api/v1/assignments/{id}/publish` | delivered |
| GET | `/api/v1/assignments` | T4 |
| PATCH | `/api/v1/assignments/{id}` | T5 |
| DELETE | `/api/v1/assignments/{id}` | T5 |
| PUT | `/api/v1/assignments/{id}/completion` | T6 |

## 5. Test plan

| Layer | Coverage |
|---|---|
| API/contract | delivered: 201/403/404/422, idempotent publish, audit row, draft hidden in dashboard |
| Unit | `end_of_local_day` boundary; state helper (T4) |
| Security | out-of-scope course equals unknown course; parent cannot write |
| Frontend | authoring form states, completion toggle, i18n key coverage (T7) |
| PostgreSQL | none specific; FK behaviour comes from F-003 |

## 6. Observability and operations

- Audit actions: `assignment.created`, `assignment.published`; T5/T6 add `updated`, `deleted`, `completion.changed`.
- No metrics in this release; structured logs carry request ids from the HTTP layer.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Due-day conversion drifts from the school timezone | Wrong deadline for every student | Single helper in `app/core/time.py`, unit tested at the day boundary |
| Publish retried by a flaky client | Duplicate audit rows | Publish is a no-op when `published_at` is set; tested |
| Listing endpoint trusts a `class_id` query parameter | Cross-class leak | T4 filters through enrolments/teaching assignments only |

## 8. Rollout and rollback

Delivered inside `feat/f003-spec-and-teaching-writes`. Rollback: revert the branch and `alembic downgrade 0002_school_structure` on a local copy; `0003`'s downgrade documents the one irreversible detail (draft instants).

## 9. Completion checklist

- [x] Write-path acceptance criteria pass (`pytest`, 10 tests in `test_teaching.py`).
- [x] Migration reviewed and tested up/down/up.
- [x] `ruff` and `mypy` clean.
- [ ] `FR-ASG-004` … `007` delivered (T4–T7).
- [ ] Frontend authoring/listing implemented.
- [ ] `Task-List.md` moved to `Done`.
