# Feature Specification — F-005 Assignments: create, publish, due dates, completion state

- **Status:** Review (teacher write path implemented; listing, completion state, and UI outstanding)
- **Owner:** Project maintainer (student)
- **Related backlog item:** `F-005` in `Task-List.md`
- **Related ADRs:** [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Related requirements:** `FR-ASG-001` … `FR-ASG-009` in `docs/SRS.md` §4.3

## 1. Problem and objective

Homework still travels by paper notes and chat groups, so a parent cannot tell what is due, when, or whether their child has finished it. F-005 gives a teacher one place to author an assignment for a class they actually teach, and gives each student and linked parent a reliable, timezone-correct view of it.

**Objective:** a teacher creates an assignment for a taught course, drafts it, and publishes it; the due date is the end of the chosen school day in `Asia/Tehran`; students and their linked parents see only published assignments for their own class, with a completion state the student controls.

## 2. Actors and permissions

| Actor | Can | Cannot |
|---|---|---|
| Teacher | Create a draft or published assignment for a course they teach; publish their own draft idempotently | Create or publish for a class they do not teach; see another teacher's drafts |
| Student | Read published assignments of their own class; mark one complete/incomplete (F-005 remainder) | Read drafts; read another class's assignments; edit content |
| Parent | Read published assignments of each linked child, per child | Read drafts; read an unlinked child's work; change completion state |
| Anonymous | — | Any endpoint (`401`) |

Wrong role on a teacher-only write returns `403 forbidden`. An identifier outside the caller's scope returns `404` with the same body as an unknown identifier (no existence oracle).

## 3. User journeys

**J1 — Teacher drafts and publishes.** A teacher opens a taught course, writes «حل تمرین‌های فصل ۲» with a due day, saves as draft (`201`, `published_at = null`), reviews it, then calls publish: the first call stamps `published_at`, a second returns the same instant (`200`).

**J2 — Student sees the week.** A student loads the dashboard: published assignments of their class appear ordered by due date with subject, due instant and completion state.

**J3 — Parent sees each child separately.** A parent with two linked children sees each child's list, never merged.

**Failure paths.** A due day in the past → `422 due_date_in_past`. A course the caller does not teach → `404 course_not_found`. A parent token on a write → `403 forbidden`. No token → `401`.

## 4. Scope

### In scope (this iteration — implemented)

- `POST /api/v1/assignments` — title, description, course, local due day, publish flag.
- `POST /api/v1/assignments/{id}/publish` — idempotent publish of the caller's own draft.
- Draft/published state stored as `published_at` (`NULL` = draft), migration `0003_learning_content`.
- `audit_log` entry for creation and publication.
- Dashboard read model hides drafts from parents and students.

### Out of scope (deferred, tracked here)

- Paginated assignment list endpoint and the `upcoming | due_today | overdue` server-computed state (FR-ASG-004).
- Editing/deleting an assignment (FR-ASG-005).
- Student completion write path and parent read of it (FR-ASG-006, FR-ASG-007); the `submissions` table exists and is read by the dashboard.
- Reminder outbox (FR-ASG-008) — belongs to F-009.
- Vue screens for authoring or listing assignments.

## 5. Functional requirements

| ID | Requirement | State |
|---|---|---|
| FR-ASG-001 | A teacher **shall** create an assignment for a taught class and subject with title, description, due date and publish state. | Implemented |
| FR-ASG-002 | The due date **shall** be stored as the UTC instant of the end of the chosen local day in the school timezone and treated as inclusive. | Implemented |
| FR-ASG-003 | Drafts **shall** be visible only to their author; published assignments to enrolled students and linked parents. | Implemented (API + dashboard reads) |
| FR-ASG-004 | Published assignments **shall** be listed by due date, paginated, with state `upcoming`/`due_today`/`overdue` computed server-side in the school timezone. | Outstanding |
| FR-ASG-005 | The authoring teacher **shall** edit or delete an assignment, recording actor and timestamp. | Outstanding |
| FR-ASG-006 | A student **shall** mark a published assignment complete or incomplete, idempotently, and parents **shall** see it read-only. | Outstanding (read-only state already shown from `submissions`) |
| FR-ASG-007 | A parent **shall** see each linked child's assignments and completion separately. | Partly (single child per dashboard today) |
| FR-ASG-008 | Reminders **shall** be enqueued in the same transaction and delivered after commit. | Deferred to F-009 |
| FR-ASG-009 | An assignment whose due date precedes creation, or whose class is outside the teacher's scope, **shall** be rejected. | Implemented (`422`, `404`) |

## 6. Business rules and invariants

- **BR-1** A due instant strictly before the request instant is rejected; the end of today is accepted.
- **BR-2** `published_at IS NULL` means draft. Publishing sets it once and never changes it again (idempotent).
- **BR-3** The authoring scope is `teaching_assignments.teacher_user_id`; a course id from the request is never trusted as proof of scope.
- **BR-4** Title is trimmed and whitespace-collapsed, 2–150 characters; description ≤ 2000 characters and optional.
- **BR-5** Every creation and publication writes one `audit_log` row without student names or personal data.

## 7. UX/API behavior

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| POST | `/api/v1/assignments` | teacher of the course | `201 AssignmentRead` | 401, 403 `forbidden`, 404 `course_not_found`, 422 `due_date_in_past` |
| POST | `/api/v1/assignments/{id}/publish` | teacher author | `200 AssignmentRead` | 401, 403, 404 `assignment_not_found` |

```
AssignmentCreate = { course_id, title, description?, due_on: "YYYY-MM-DD", publish: bool=false }
AssignmentRead   = { id, course_id, title, description|null, due_at, published_at|null }
```

Errors use `application/problem+json`. Persian copy for the teacher screens lives in `apps/web/src/shared/i18n/fa.ts`; the API returns codes and Persian `detail` only.

## 8. Data impact

- Existing tables only: `assignments` gained `description` and a nullable `published_at` in `0003_learning_content`; `course_id` references `teaching_assignments` (F-003).
- Index on `assignments.due_at` (existing) and `published_at`.
- No deletion. Downgrade of `0003` stamps unpublished rows with the current instant; documented in the migration.

## 9. Security and privacy

- Scope comes from `teaching_assignments` rows, filtered in SQL; no fetch-then-check.
- Unknown and out-of-scope course ids return identical `course_not_found` bodies.
- No personal data in logs or audit metadata; only ids and flags.
- Minors' assignment completion is not exposed outside the class and the linked parent.

## 10. Edge cases

- **End of local day:** a due day of today yields `23:59:59.999999 +03:30` → UTC, accepted.
- **Timezone:** DST is not observed in Iran today, but the conversion lives only in `app/core/time.py`.
- **Publish twice:** the second call returns the stored instant without a second audit row.
- **Deleted/renamed course:** the FK is `ON DELETE CASCADE`, so assignments follow the course.
- **Draft of a deactivated teacher:** not visible to anyone but that (now blocked) account.

## 11. Acceptance criteria

1. **Given** a teacher of course A, **when** they post with `publish: true`, **then** the response is `201`, `published_at` is set, and `due_at` equals the UTC end of the requested local day.
2. **Given** a parent token, **when** they post an assignment, **then** the response is `403 forbidden`.
3. **Given** a teacher of course A, **when** they post against course B, **then** the response is `404 course_not_found`.
4. **Given** a due day yesterday, **when** the teacher posts, **then** the response is `422 due_date_in_past`.
5. **Given** a draft, **when** publish is called twice, **then** both responses are `200` with the same `published_at` and exactly one `assignment.published` audit row exists.
6. **Given** a draft, **when** a student loads the dashboard, **then** the draft does not appear.
7. **Given** a created assignment, **then** an `assignment.created` audit row exists with the course id and publish flag.

## 12. Test strategy

- API/contract: `apps/api/tests/test_teaching.py` (201, 403, 404, 422, idempotent publish, audit, draft hidden in dashboard).
- Unit: due-date conversion in `app/core/time.py`.
- Outstanding with the deferred items: pagination/state tests, completion idempotency, edit/delete audit, UI component tests.
- PostgreSQL: none specific to F-005 beyond F-003 constraints.

## 13. Dependencies and open questions

- **Depends on:** F-002 (roles, tokens), F-003 (teaching scope), F-004 for the weekly view.
- **Open:** Should editing a published assignment notify students (F-009)? Should a parent be able to mark an assignment "seen"? Both deferred; no data-integrity impact.

## 14. Definition of Ready

- [x] `Task-List.md` entry exists (F-005).
- [x] SRS requirements `FR-ASG-001` … `009` exist and are testable.
- [x] Write path and migration implemented with tests.
- [ ] Remaining requirements scheduled (`FR-ASG-004` … `007`).
- [x] `PLAN.md` describes both the delivered and remaining work.
