# Feature Specification — F-003 School structure: classes, enrolments, parent–child links, teaching assignments

- **Status:** Review — backend implemented in migration `0004_people_structure` (frontend cards and PostgreSQL-specific tests outstanding)
- **Owner:** Project maintainer (student)
- **Related backlog item:** `F-003` in `Task-List.md`
- **Related ADRs:** [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md), [ADR-0002](../../adr/0002-database-environments.md)
- **Related requirements:** `FR-PPL-001` … `FR-PPL-008` in `docs/SRS.md` §4.2, permission matrix §3.2, `NFR-AUD-001`, `NFR-AUD-003`

## 1. Problem and objective

Every later feature is scoped by *who a person is related to*: a parent may read only their own children's data, a student only their own class, a teacher only the classes and subjects they teach. Today the codebase reads that structure from a demo-shaped model (`class_groups`, `students.guardian_user_id`, `courses`) that F-003 was never approved for, and no endpoint exposes the relationships a client needs. Because the permission boundary is the whole product's security model, it must be modelled and tested once, properly, before timetable, assignments, announcements, and grades build on it.

**Objective:** the database holds one academic year, its classes and periods, student enrolments, parent–child links, and teaching assignments; the API authorizes every child-scoped read from those stored relationships only; and an out-of-scope identifier is indistinguishable from an unknown one.

## 2. Actors and permissions

| Actor | Can | Cannot |
|---|---|---|
| Anonymous visitor | — | Reach any `/api/v1/people/*` endpoint (`401`) |
| Parent | Read own profile's linked children, each child's class, grade level, homeroom teacher name, and subjects with teacher names | Read any child not linked to them; list children of other families; change links |
| Student | Read own class, grade level, homeroom teacher, subjects with teacher names, and own profile | Read another student's record, even in the same class |
| Teacher | Read the classes and subjects it teaches, and the roster (name + student number only) of a class it teaches | Read classes it does not teach; read grades, guardians, or contact data of students |
| School office (human, outside the system) | Supplies class lists and links to the maintainer, who loads them with an audited script | Log in; there is no administrator role in this release (SRS §11) |

Authorization is enforced server-side on every request. The SPA hiding a control is never the boundary (`AGENTS.md` §8, §10).

## 3. User journeys

**J1 — Parent sees linked children.** `/dashboard` (parent role) → `GET /people/me/children` → each child shows name, class name, grade level, homeroom teacher. A second, unlinked family's child never appears.

**J2 — Parent opens one child.** `GET /people/students/{student_id}` → if linked, the child's class and subjects; if not linked, `404 student_not_found` — byte-identical to an id that does not exist.

**J3 — Teacher sees taught classes.** `GET /people/me/classes` → only classes where a `teaching_assignments` row names this teacher, with subject list. A class taught only by a colleague does not appear.

**J4 — Teacher opens a roster.** `GET /people/classes/{class_id}/students` → names and student numbers; `404 class_not_found` if the class is not taught by the caller.

**J5 — Maintainer loads structure.** A script run against a database applies one academic year, classes, periods, enrolments, parent links, and teaching assignments, writes one `audit_log` record per applied batch, and is safe to re-run.

**Failure paths.** No token → `401`. Wrong role for the endpoint → `403 forbidden` *only* when the caller's role can never access the resource type; an identifier outside the caller's own scope is always `404` with the same body and timing class as an unknown id (no existence oracle).

## 4. Scope

### In scope

- `academic_years`, `classes`, `periods`, `enrolments`, `parent_links`, `teaching_assignments` tables with constraints and indexes.
- One active academic year at a time; start/end as dates in the school timezone.
- Relationship-scoped read endpoints under `/api/v1/people`.
- A relationship-based authorization dependency shared by all future child-scoped endpoints.
- Audited maintainer script(s) for provisioning, idempotent and re-runnable.
- Migration of the demo-shaped tables from `0002_school_structure` to the target model, with backfill of existing demo data.
- Persian/RTL strings for every new message, in `apps/web/src/shared/i18n/fa.ts`.
- Minimal web surface: parent dashboard child list, teacher class list, and a student "my class" card read from the new endpoints.

### Out of scope

- Any administrator role or admin UI (ADR-0005, SRS §11).
- Creating/editing classes, links, or enrolments through the API. Provisioning is script-only in this release.
- Timetable grids (F-004), assignments (F-005), announcements (F-006), grades (F-007). F-003 only exposes the structure they will consume.
- Importing files (CSV/Excel) from the office; the script reads a checked-in or operator-supplied JSON/YAML file.
- Guardians without accounts, multiple guardians per child, and relationship-type UI.

## 5. Functional requirements

`FR-PPL-001` … `FR-PPL-008` are normative in `docs/SRS.md` §4.2 and are not restated as new IDs. This table fixes the implementation-level behaviour each one must satisfy, then adds requirements this SPEC introduces.

| ID | Requirement |
|---|---|
| FR-PPL-001 | A class **shall** belong to exactly one academic year and one grade level (`1`–`12`), have a unique name within its academic year, an optional `homeroom_teacher_id` referencing a user with role `teacher`, and an optional room. |
| FR-PPL-002 | An enrolment **shall** reference one student user and one class; the pair `(student_user_id, academic_year_id)` **shall** be unique, and a second enrolment in the same year **shall** be rejected with `409 enrolment_exists`. |
| FR-PPL-003 | A parent link **shall** reference one parent user, one student user, and a relationship type from `{mother, father, guardian}`; `(parent_user_id, student_user_id)` **shall** be unique; one parent **shall** hold several links. |
| FR-PPL-004 | A teaching assignment **shall** reference one class, one subject, and one teacher user; `(class_id, subject_id)` **shall** be unique (one teacher per subject per class); the set of a teacher's assignments **shall** be the authoring scope F-005/F-006/F-007 consume. |
| FR-PPL-005 | Exactly one academic year **shall** be `active`; activating a year **shall** deactivate the previous one in the same transaction; start/end **shall** be stored as dates interpreted in `SCHOOL_TIMEZONE`. |
| FR-PPL-006 | The API **shall** derive the caller's scope from stored relationships on every request and **shall not** accept a client-supplied parent, student, or teacher identifier as proof of relationship. |
| FR-PPL-007 | List endpoints **shall** return only in-scope rows; a single-item endpoint **shall** return `404 <resource>_not_found` for both unknown and out-of-scope identifiers. |
| FR-PPL-008 | Structure changes **shall** be applied only by maintainer scripts that write an `audit_log` entry (`action = "structure.provision"`, target = academic year id, metadata = counts and source file name). |
| FR-PPL-009 | `GET /api/v1/people/me/children` **shall** return each linked child as `{student_id, full_name, student_no, class: {id, name, grade_level, room} | null, homeroom_teacher_name | null}` for a parent, `[]` for a parent with no links, and `403 forbidden` for a non-parent. |
| FR-PPL-010 | `GET /api/v1/people/me/classes` **shall** return each class taught by the caller with its subjects and the caller's homeroom classes marked, `[]` when none, and `403 forbidden` for a non-teacher. |
| FR-PPL-011 | `GET /api/v1/people/classes/{class_id}/students` **shall** return `[{student_id, full_name, student_no}]` ordered by `full_name` to a teacher of that class and `404 class_not_found` to everyone else. |
| FR-PPL-012 | `GET /api/v1/people/students/{student_id}` **shall** return class, grade level, subjects and teacher names to a linked parent, the student themself, or a teacher of the student's class; `404 student_not_found` otherwise. |
| FR-PPL-013 | `GET /api/v1/people/structure` **shall** return the active academic year, its periods, and the caller's own scope summary (children, taught classes, or own class) in one response, and **shall** be the only endpoint the dashboard needs for structure. |
| FR-PPL-014 | Every authorization denial on a child-scoped endpoint **shall** write a security event that contains the endpoint and outcome but no payload, name, or identifier (`NFR-AUD-003`). |

## 6. Business rules and invariants

- **BR-1** One active academic year. `academic_years.status ∈ {planned, active, archived}`; the database enforces at most one `active` row through a partial unique index (PostgreSQL) and a guarded application check (SQLite).
- **BR-2** A student has at most one active enrolment per academic year; historical enrolments are kept and are never deleted by the application.
- **BR-3** A class belongs to the same academic year as every enrolment that references it; a mismatch is a `422` on the provisioning script and a constraint violation at the database level where the engine supports it.
- **BR-4** Grade level of a class is `1`–`12`; period numbers are `1`–`8`, unique per academic year with `starts_at < ends_at`, both `HH:MM` in the school timezone.
- **BR-5** A class name is unique within its academic year (`«نهم — الف»` may exist in 1404 and in 1405).
- **BR-6** Relationship type is descriptive metadata only; every parent link grants the same read scope, and no link grants write scope.
- **BR-7** A teacher's scope is the union of its teaching assignments and homeroom classes; losing an assignment revokes access on the next request with no cache to invalidate (no server-side caching of scope in this release).
- **BR-8** Deactivating a user (`is_active = false`) removes their access to every scoped endpoint immediately; their links and enrolments remain for the record.
- **BR-9** Provisioning is idempotent: re-running the same file produces no duplicate rows and writes one audit record per run.

## 7. UX/API behavior

### 7.1 Pages

| Route | Purpose | States |
|---|---|---|
| `/dashboard` (parent) | «فرزندان من» list: name, class, grade level, homeroom teacher; link to each child card | loading, empty ("هنوز فرزندی به حساب شما متصل نشده است."), loaded, error |
| `/dashboard` (teacher) | «کلاسهای من»: class name, subjects, roster count, «فهرست دانشآموزان» | loading, empty, loaded, error |
| `/dashboard` (student) | «کلاس من»: class, grade level, homeroom teacher, subjects | loading, loaded, error (no enrolment yet) |

All labels and messages come from `apps/web/src/shared/i18n/fa.ts`; no component hard-codes strings.

### 7.2 API contract

Errors use `application/problem+json` with `type`, `title`, `status`, `code`, `detail`, optional `errors[]`.

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| GET | `/api/v1/people/structure` | Bearer, any role | `200` `StructureResponse` | 401 |
| GET | `/api/v1/people/me/children` | Bearer, `parent` | `200` `ChildSummary[]` | 401, 403 `forbidden` |
| GET | `/api/v1/people/me/classes` | Bearer, `teacher` | `200` `TaughtClass[]` | 401, 403 `forbidden` |
| GET | `/api/v1/people/classes/{class_id}/students` | Bearer, teacher of class | `200` `RosterEntry[]` | 401, 404 `class_not_found` |
| GET | `/api/v1/people/students/{student_id}` | Bearer, in scope | `200` `StudentDetail` | 401, 404 `student_not_found` |

```
ChildSummary   = { student_id, full_name, student_no, class: ClassSummary|null, homeroom_teacher_name: string|null }
ClassSummary   = { id, name, grade_level, room }
TaughtClass    = { id, name, grade_level, room, is_homeroom, subjects: [{id, name}] }
RosterEntry    = { student_id, full_name, student_no }
StudentDetail  = { student_id, full_name, student_no, class: ClassSummary|null, subjects: [{id, name, teacher_name}] }
StructureResponse = { academic_year: {id, title, starts_on, ends_on, status}|null,
                      periods: [{number, starts_at, ends_at}],
                      scope: {kind: "parent"|"student"|"teacher", children?: ChildSummary[], classes?: TaughtClass[], student?: StudentDetail} }
```

Out-of-scope and unknown ids both return:

```json
{"type":"about:blank","title":"Not Found","status":404,"code":"student_not_found","detail":"دانشآموز یافت نشد."}
```

## 8. Data impact

### 8.1 Target tables

| Table | Key columns | Constraints / indexes |
|---|---|---|
| `academic_years` | `id`, `title` («۱۴۰۴–۱۴۰۵»), `starts_on`, `ends_on`, `status` | unique `title`; partial unique `status = 'active'`; index `starts_on` |
| `classes` | `id`, `academic_year_id`, `name`, `grade_level`, `room?`, `homeroom_teacher_id?` | FK year `RESTRICT`, FK teacher `SET NULL`; unique `(academic_year_id, name)`; check `grade_level between 1 and 12`; index `academic_year_id` |
| `periods` | `id`, `academic_year_id`, `number`, `starts_at`, `ends_at` | unique `(academic_year_id, number)`; check `number between 1 and 8`; check `starts_at < ends_at` |
| `enrolments` | `id`, `student_user_id`, `class_id`, `academic_year_id`, `enrolled_on`, `status` | unique `(student_user_id, academic_year_id)`; FKs `CASCADE` on class/year deletion; index `class_id` |
| `parent_links` | `id`, `parent_user_id`, `student_user_id`, `relationship`, `created_at` | unique `(parent_user_id, student_user_id)`; index `student_user_id`; FKs `CASCADE` |
| `teaching_assignments` | `id`, `class_id`, `subject_id`, `teacher_user_id` | unique `(class_id, subject_id)`; index `teacher_user_id`; FKs `CASCADE` |

`enrolments.student_user_id` references `users.id` (role `student`); the provisioning script validates the role, not the database.

### 8.2 Migration from `0002_school_structure`

The demo tables are not discarded: `class_groups` → `classes` (rename + add `academic_year_id`, `homeroom_teacher_id`, replace the global unique `name` with `(academic_year_id, name)`), `students` → `enrolments` (rename; `user_id` → `student_user_id`; `class_id` kept; drop `guardian_user_id`, `student_no` moves to a `student_profiles`-free column set described below), `students.guardian_user_id` → `parent_links`, `courses` → `teaching_assignments` (drop `room`, which moves to `classes`/`periods` usage).

`student_no` is kept on `enrolments` for now (unique per academic year) so F-004…F-007 and the roster endpoint keep working without a second join; a later identity cleanup may move it to a student profile table. Migration `0004` runs a backfill that creates academic year «۱۴۰۴–۱۴۰۵», attaches every existing class to it, converts each `students` row into one `enrolments` row, and each non-null `guardian_user_id` into one `parent_links` row with `relationship = 'guardian'`.

SQLite requires `batch_alter_table` for every rename/FK/constraint change; the migration must be tested on a copy of `apps/api/var/dev.db` and on a freshly created database. Downgrade drops the new columns and renames tables back; it does **not** restore dropped data (documented in the migration docstring).

## 9. Security and privacy

- Every scoped query filters by the caller's stored relationships inside the same SQL statement; no "fetch then check in Python" path that could be forgotten.
- Out-of-scope and unknown identifiers return identical status, body, and code (no existence oracle); denials are logged with endpoint and outcome only.
- The roster endpoint exposes name and student number only — never email, guardian, grades, or attendance.
- Provisioning scripts read a local file path from the command line, never accept a URL, and print counts, not personal data.
- Audit records store actor (`maintainer:<os user>`), action, target year, counts, and the source file's basename; never row contents.

## 10. Edge cases

- Student with no active enrolment this year → `class: null` in every payload; UI shows «ثبتنام شما برای این سال تحصیلی ثبت نشده است.».
- Parent whose child has no class → child appears with `class: null`.
- Teacher who is only a homeroom teacher, with zero teaching assignments → class still returned by `/me/classes` with `is_homeroom = true`.
- Teacher with assignments in two academic years → only the active year's classes are returned by `/me/classes`.
- Two active academic years attempted concurrently → second transaction fails with `409 academic_year_conflict`.
- Duplicate enrolment in the provisioning file → the whole file is rejected before any write (validate-then-apply), exit code `2`.
- Deactivated student → parent still sees the child row but the student's own `/students/{id}` returns `403 account_disabled`; deactivation never widens access.
- Empty structure file → no-op with an audit row stating zero counts.
- School timezone changed between runs → dates re-interpreted in the new zone; the script warns when `SCHOOL_TIMEZONE` differs from the value recorded in the previous audit metadata.

## 11. Acceptance criteria

1. **Given** two families with one child each, **when** parent A calls `/people/me/children`, **then** exactly one child is returned and B's child is absent.
2. **Given** parent A and B's real child id, **when** A calls `/people/students/{id}`, **then** the response is `404 student_not_found` with the same body as a random UUID.
3. **Given** a teacher teaching «ریاضی» to class 9-A only, **when** they call `/people/me/classes`, **then** only 9-A is returned with `subjects = [ریاضی]`; **and** `/people/classes/{9-B}/students` returns `404 class_not_found`.
4. **Given** an existing enrolment, **when** the provisioning script is run twice with the same file, **then** row counts are unchanged and exactly two `structure.provision` audit rows exist.
5. **Given** academic year 1404 is active, **when** a second year is activated, **then** 1404 becomes `archived` and exactly one row has `status = 'active'`.
6. **Given** a student user without an enrolment, **when** they load `/dashboard`, **then** the page renders the "no enrolment" message instead of failing.
7. **Given** the migrated `dev.db`, **when** the API starts and the parent/student/teacher demo accounts log in, **then** their dashboards render the same class, roster, and subject data they showed before the migration.
8. **Given** any scoped endpoint, **when** the request has no token, **then** the response is `401` and no relationship query runs.

## 12. Test strategy

- **Unit:** scope resolver (parent link, enrolment, teaching assignment) against an in-memory session; provisioning file validator (duplicate, unknown email, wrong role, inactive year).
- **API/contract:** each endpoint for each role — in-scope `200`, out-of-scope `404`, wrong-role `403`, unauthenticated `401`; body equality between unknown and out-of-scope.
- **Security:** parametrized test asserting no endpoint leaks a name, class, or count for a foreign id; audit row asserted for each denial.
- **Database:** migration up/down/up on a SQLite copy; constraint tests for duplicate enrolment, duplicate class name within a year, second active year, `grade_level` and period bounds.
- **PostgreSQL:** partial unique index on `academic_years.status`, concurrent activation race (two sessions), FK `RESTRICT` behaviour — run when a PostgreSQL test database is available; skipped with an explicit marker otherwise.
- **Frontend:** three dashboard states per role (loading/empty/loaded), i18n key coverage, axe smoke on the updated dashboards.
- **Script:** idempotency test running the script twice against a temp database and comparing counts and audit rows.

## 13. Dependencies and open questions

**Dependencies:** F-002 (users, roles, audit log) is `Done`; ADR-0004 (time model) and ADR-0005 (roles) are `Accepted`.

**Decisions taken in this SPEC** (previously open):

1. **Adopt the target model rather than keep the demo model.** The demo tables are renamed and extended in `0004` instead of coexisting with duplicates, so there is exactly one representation of a class, an enrolment, and a teaching assignment.
2. **Provisioning stays script-only.** No admin role in this release (SRS §11); no write endpoints for structure.
3. **`student_no` stays on `enrolments`** for F-004…F-007, with a note to revisit in a later identity cleanup.

**Open questions (non-blocking for the SPEC, blocking for PLAN step 6):**

- Q1: Should a class allow a second teacher per subject (team teaching)? Current answer: no — `unique(class_id, subject_id)` — revisit if the school asks.
- Q2: Do guardians without accounts need a record? Current answer: no; a link always references a `users` row.
- Q3: Is «۱۴۰۴–۱۴۰۵» the correct title format for display, or should the academic year carry Jalali start/end strings as well? API keeps ISO dates; the UI formats Jalali.

## 14. Definition of Ready

- [x] `Task-List.md` entry exists for F-003.
- [x] SRS requirements `FR-PPL-001`…`008` exist and are testable.
- [x] ADR-0004 and ADR-0005 accepted.
- [x] Data-model decision recorded (§13).
- [x] Acceptance criteria written in verifiable Given/When/Then form.
- [ ] SPEC reviewed and status moved to `Approved` (human approval still required).
- [x] `PLAN.md` written; T1–T5 implemented, T6 (frontend) outstanding.
