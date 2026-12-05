# Implementation Plan — F-003 School structure: classes, enrolments, parent–child links, teaching assignments

- **Status:** In Progress (T1–T5 done, T6 frontend outstanding, T7 partially done)
- **Related SPEC:** [`SPEC.md`](./SPEC.md)
- **Related ADRs:** [ADR-0002](../../adr/0002-database-environments.md), [ADR-0004](../../adr/0004-academic-time-model.md), [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Backlog:** `F-003` in `Task-List.md`

## 1. Implementation approach

Build the relationship layer as a new `people` module next to `identity` and `dashboard`, following the modular-monolith boundaries in `docs/ARCHITECTURE.md` §5:

```
app/models/school.py (extended)  →  app/repositories/people_repository.py
                                →  app/services/people_service.py
                                →  app/api/v1/people.py
apps/web/src/modules/people/    →  api.ts, types.ts, composables, dashboard cards
```

Key design points:

1. **One scope resolver.** `app/services/people_service.py::resolve_scope(session, user)` returns a frozen `Scope` dataclass (`kind`, `child_ids`, `class_ids`, `taught_subject_ids`). Every scoped query takes the `Scope`, never a raw id from the request. A new dependency `get_scope` in `app/api/deps.py` builds it once per request from `get_current_user`.
2. **404 for outside scope.** Single-item endpoints resolve through the scope (`WHERE student_id IN scope.child_ids`), so the "not found" and "not yours" paths are the same SQL, the same handler, and the same body.
3. **Rename-and-extend migration.** `0004_people_structure` moves the demo tables to the SPEC §8.1 model using `batch_alter_table` (SQLite) and backfills the active academic year, enrolments, and parent links.
4. **Governed provisioning.** `scripts/provision_structure.py` validates the whole file (`validate` phase) and only then applies it in a single transaction (`apply` phase), writing one audit row. `--dry-run` prints counts only.
5. **Dashboard keeps working.** The dashboard service switches its class/roster/subject reads from `students`/`courses` to `enrolments`/`teaching_assignments` in the same change, so no intermediate commit leaves the app broken.

## 2. Ordered tasks

### T1 — Model and migration (Red first)

- **Files:** `apps/api/app/models/school.py`, new `apps/api/alembic/versions/0004_people_structure.py`, `apps/api/tests/test_people_migration.py`.
- **Red:** tests that assert the target tables/constraints exist: unique `(student_user_id, academic_year_id)`, unique `(academic_year_id, name)`, unique `(class_id, subject_id)`, `grade_level` bounds, one `active` year, and that the backfill produced one enrolment and one parent link per legacy row.
- **Green:** add `AcademicYear`, `Period`, `Class` (renamed), `Enrolment`, `ParentLink`, `TeachingAssignment`; write the migration with `upgrade()`/`downgrade()` and a tested backfill.
- **Refactor:** keep `ClassGroup`/`Student`/`Course` aliases only where the dashboard imports them today, or update those imports in the same task.
- **Docs:** migration docstring records the irreversible parts (dropped `guardian_user_id`, `courses.room`).

### T2 — Scope resolver and authorization dependency

- **Files:** new `app/services/people_service.py` (`Scope`, `resolve_scope`), `app/api/deps.py` (`get_scope`, `require_role`), `app/core/errors.py` if a shared `not_found` helper is missing.
- **Red:** unit tests with an in-memory database: parent scope contains exactly linked student ids; teacher scope contains taught class ids plus homeroom classes for the active year; student scope contains the own enrolment; inactive user → `403`.
- **Green:** implement `resolve_scope` with three indexed selects and no N+1.
- **Refactor:** cache nothing; document why (BR-7).

### T3 — Read endpoints

- **Files:** `app/api/v1/people.py`, `app/schemas/people.py`, `app/api/v1/__init__.py` (router include), `tests/test_people_api.py`.
- **Red:** the acceptance-criteria matrix as parametrized tests: `200` in scope, `404` out of scope with byte-equal body to unknown id, `403` for the wrong role, `401` unauthenticated, plus roster payload redaction (no email/guardian).
- **Green:** implement the five endpoints of SPEC §7.2 from the scope, ordered deterministically (`ORDER BY full_name`, `ORDER BY name`).
- **Refactor:** one serializer per payload type; no endpoint builds a dict inline.

### T4 — Provisioning script

- **Files:** new `apps/api/scripts/provision_structure.py`, `apps/api/scripts/fixtures/structure.demo.json`, `tests/test_provision_structure.py`.
- **Red:** duplicate enrolment → exit `2` and zero writes; unknown email → exit `2`; teacher-role mismatch on `homeroom_teacher_id` → exit `2`; run twice → identical counts, two audit rows; `--dry-run` writes nothing and no audit row.
- **Green:** validate-then-apply with one transaction, `audit_log` via the existing writer, counts in `--json` for operators.
- **Refactor:** share the school-timezone date parsing with `app/core/time.py`; never call `zoneinfo` directly (ADR-0004).

### T5 — Dashboard integration

- **Files:** `app/services/dashboard_service.py`, `app/schemas/dashboard.py`, `apps/api/tests/test_dashboard*.py`.
- **Red:** existing dashboard tests must still pass after the source tables change; new test asserts the teacher dashboard lists homeroom-only classes and the student dashboard renders without an enrolment.
- **Green:** rewrite the class/roster/subject queries against `enrolments`/`teaching_assignments`; remove direct `zoneinfo` use in favour of `app/core/time.py` (known TR-005 violation).
- **Refactor:** delete the now-dead helpers that read `Student.class_id` and `Course.teacher_id`.

### T6 — Frontend

- **Files:** `apps/web/src/modules/people/{api.ts,types.ts}`, `apps/web/src/modules/dashboard/**`, `apps/web/src/shared/i18n/fa.ts`, `apps/web/src/modules/people/tests/*.spec.ts`.
- **Red:** component tests for the three dashboard states (loading/empty/loaded) per role and an i18n coverage test that every new key exists in `fa`.
- **Green:** the child list, taught-class list, and «کلاس من» card, all strings from `fa`.
- **Refactor:** reuse the existing card/list primitives instead of new ones.

### T7 — Documentation and status

- **Files:** `Task-List.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md` (§6 data model: replace the demo model description), `CHANGELOG.md`, `README.md` (provisioning command), `docs/runbooks/local-development.md`.
- **Green:** status F-003 → `In Progress` → `Done`; document `provision_structure.py` usage and the migration/backup step.

## 3. Database and migration plan

1. **Order:** create `academic_years`, `periods`, `parent_links`, `teaching_assignments` → rename `class_groups` → `classes` and add columns → rename `students` → `enrolments`, add `academic_year_id`, `status`, keep `student_no` → backfill → add constraints/indexes.
2. **Backfill:** insert the active year from the SPEC; set `classes.academic_year_id`; convert `students` rows; convert non-null `guardian_user_id` to `parent_links` with `guardian`; rename `courses` → `teaching_assignments` and drop `room` after copying it to `classes.room` where empty.
3. **SQLite:** every alteration through `op.batch_alter_table(..., recreate="always")`; constraints added inside the batch block; verified on a copy of `apps/api/var/dev.db` **and** on a fresh database (`alembic upgrade head` from empty).
4. **PostgreSQL:** partial unique index `CREATE UNIQUE INDEX uq_academic_years_active ON academic_years (status) WHERE status = 'active'`; application-level guard mirrors it for SQLite.
5. **Rollback:** `downgrade()` renames back and drops added columns; it cannot restore `students.guardian_user_id` or `courses.room` values that were moved, and the docstring says so. Operators take a database file/`pg_dump` backup first.
6. **No destructive step in `upgrade()`**: no `DROP TABLE`, no data deletion; legacy columns not needed by the target model are dropped only in a later `0006_*` cleanup migration after F-004/F-005 land.

## 4. API and frontend plan

- Five endpoints from SPEC §7.2 plus the `get_scope` dependency; routers registered under `/api/v1/people`.
- Schemas in `app/schemas/people.py` with `model_config = ConfigDict(from_attributes=True)`; no ORM object crosses the API boundary.
- The SPA calls `/people/structure` once per dashboard load and renders from it; child cards and class cards are presentational components under `modules/people`.
- Errors are mapped to Persian strings in `fa.ts`; the API returns codes only.

## 5. Test plan

| Layer | Tests |
|---|---|
| Unit | scope resolver (3 roles × in/out scope), provisioning validator, date parsing in `app/core/time.py` |
| API/contract | 5 endpoints × 4 access outcomes, byte-equal 404 bodies, roster redaction, deterministic ordering |
| Database | migration up/down/up on SQLite copy, constraint violations, backfill counts, idempotent provisioning |
| PostgreSQL | partial unique active-year index, two-session activation race, FK `RESTRICT` on year deletion |
| Security | no-existence-oracle parametrized test, audit row per denial, deactivated user loses access immediately |
| Frontend | dashboard states per role, i18n key coverage, axe smoke on the three dashboards |
| Non-goal | no Playwright E2E in this feature; added with F-005 |

Gates for completion: `ruf check` + `mypy app` + `pytest` in `apps/api`, and `lint` + `typecheck` + `test` + `build` in `apps/web`.

## 6. Observability and operations

- Structured log line per denial: `event=authorization.denied endpoint=... outcome=not_found` with no payload.
- Audit rows for provisioning (`structure.provision`) carry counts and the source file's basename.
- Runbook addition: how to apply a structure file, how to roll back a migration, how to verify the active-year invariant with one SQL query.
- No metrics endpoint in this release; logs are the observable surface (F-010 adds metrics).

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Migration on a populated `dev.db` fails midway | Local data loss | Test on a copy first; single transaction; documented backup step; no `DROP TABLE` in `upgrade()` |
| Dashboard breaks between T1 and T5 | App unusable mid-feature | T1 and T5 land in the same branch, and the branch is only merged when all gates pass |
| Scope resolver drifts from the SRS matrix | Security hole | The API matrix test enumerates every row of SRS §3.2 that F-003 owns |
| SQLite cannot express the partial unique index | Two active years locally | Application guard in the service + PostgreSQL index; test both paths |
| `student_no` on `enrolments` | Slight denormalization | Accepted in SPEC §13; revisit in identity cleanup |

## 8. Rollout and rollback

- **Rollout:** single branch `feat/f003-school-structure`; migration applied to the local database after a backup copy; demo seed updated to the new model; status flipped in `Task-List.md` only after all gates pass.
- **Rollback:** `alembic downgrade 0002_school_structure` plus restore of the database copy; the API reverts with the branch. No production deployment exists yet, so there is no data-loss window outside the operator's local copy.

## 9. Completion checklist

- [x] Backend acceptance criteria pass (`tests/test_people.py`, 10 tests).
- [x] Tests added for scope, no-existence-oracle, wrong role, roster redaction and denial audit.
- [x] Relevant SQLite tests pass (53 total).
- [ ] PostgreSQL integration/concurrency tests (partial unique active-year index, activation race, FK `RESTRICT`) — no PostgreSQL server available; not run.
- [x] `ruff`, `mypy`, `pytest` pass in `apps/api`.
- [ ] `eslint`, `vue-tsc`, `vitest`, `vite build` — unchanged in this change and not rerun.
- [x] Migration reviewed, tested up/down/up on a copy of `dev.db`, and documented.
- [x] Security/privacy review: scoped SQL, identical 404 bodies, roster redaction, `security.denied` audit.
- [ ] `Task-List.md`, `ROADMAP.md`, `CHANGELOG.md`, `README.md` updated; frontend cards (T6) and runbook still outstanding.
