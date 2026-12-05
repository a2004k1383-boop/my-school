# Implementation Plan — F-006 Announcements: class targeting, publish, read/unread state

- **Status:** In Progress (T1–T3 delivered; T4–T6 outstanding)
- **Related SPEC:** [`SPEC.md`](./SPEC.md)
- **Related ADRs:** [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Backlog:** `F-006` in `Task-List.md`

## 1. Implementation approach

An announcement is targeted at exactly one **class** owned by a teaching assignment. Writes reuse the teacher-scope check already used by assignments (`teaching_assignments.teacher_user_id == caller.id`), so there is one authorization rule for all teacher-authored content. Draft/publish uses `published_at IS NULL` exactly like F-005.

Read state is deliberately not stored yet; the dashboard read model filters to published rows targeted at the caller's class (or legacy whole-school rows). Deferred work adds `announcement_reads` and the feed endpoints.

## 2. Ordered tasks

### T1 — Schema and targeting columns (delivered)

- **Files:** `alembic/versions/0003_learning_content.py`, `app/models/school.py`.
- **Test first:** an announcement created with `class_id`/`author_id` round-trips; `published_at` may be null.
- **Implementation:** add `class_id` (FK `classes`, cascade), `author_id` (FK users, set null), nullable `published_at`, indexes.
- **Note:** legacy rows keep `audience` and null `class_id`.

### T2 — Publish service (delivered)

- **Files:** `app/services/teaching_service.py`, `app/schemas/teaching.py`.
- **Test first:** `tests/test_teaching.py::test_announcement_targets_only_a_taught_class` — `201` for the taught class, `404 class_not_found` for a foreign class, author id echoed.
- **Implementation:** `create_announcement` validates the taught class, trims the body, stores draft or published, writes `announcement.drafted` / `announcement.published`; `publish_announcement` joins through `teaching_assignments` so only the author can publish.
- **Refactor:** the audit helper (`_audit`) is shared with assignments and grades.

### T3 — Endpoints and dashboard filtering (delivered)

- **Files:** `app/api/v1/teaching.py`, `app/api/v1/router.py`, `app/services/dashboard_service.py`.
- **Implementation:** `POST /announcements`, `POST /announcements/{id}/publish`; dashboard query adds `published_at IS NOT NULL`.
- **Evidence:** endpoint tests green; draft announcement test in the dashboard suite.

### T4 — Read state and unread count (outstanding)

- **Files:** new `announcement_reads` table in `0005_*` migration, `app/services/announcement_service.py`, `app/api/v1/announcements.py`.
- **Test first:** mark read twice → one row, `204`/`200` both times; unread count for a parent with two children in one class counts the notice once; marking another user's notice read is impossible (read is always the caller's own).
- **Implementation:** `INSERT ... ON CONFLICT DO NOTHING` on `(announcement_id, user_id)`; the count is a single `COUNT` with `NOT EXISTS` on the caller's own read rows.

### T5 — Feed, delete/archive (outstanding)

- **Files:** `app/api/v1/announcements.py`, `app/services/announcement_service.py`, `app/schemas/announcements.py`.
- **Test first:** newest-first pagination with a stable tiebreaker (`published_at`, `id`); author-only soft delete (`deleted_at`), hidden from every feed, audit row `announcement.deleted` retained; `404` for a foreign id.
- **Implementation:** one query joining class scope with a `deleted_at IS NULL` filter; no hard delete.

### T6 — Frontend (outstanding)

- **Files:** `apps/web/src/modules/announcements/**`, `apps/web/src/views/dashboards/**`, `apps/web/src/shared/i18n/fa.ts`.
- **Implementation:** feed list with unread badge, mark-read on open, parent dedup label («برای: علی»), teacher compose/publish form. All strings from `fa.ts`, RTL logical properties only.

## 3. Database and migration plan

- Delivered columns are part of `0003_learning_content`; `0004_people_structure` repoints `class_id` to `classes`.
- T4 adds `announcement_reads` with unique `(announcement_id, user_id)` and an index on `user_id`; T5 adds `deleted_at`/`archived_at` plus indexes. Both are additive and reversible.
- No backfill needed: absence of a read row means unread.

## 4. API and frontend plan

| Method | Path | State |
|---|---|---|
| POST | `/api/v1/announcements` | delivered |
| POST | `/api/v1/announcements/{id}/publish` | delivered |
| GET | `/api/v1/announcements` | T5 |
| POST | `/api/v1/announcements/{id}/read` | T4 |
| GET | `/api/v1/announcements/unread-count` | T4 |
| DELETE | `/api/v1/announcements/{id}` | T5 (soft delete) |

## 5. Test plan

| Layer | Coverage |
|---|---|
| API/contract | delivered: 201/403/404, author id, draft hidden in dashboard |
| Security | out-of-scope class equals unknown class; parent cannot write |
| Integration | read-state idempotency, unread count dedup (T4) |
| Frontend | feed states, unread badge, i18n keys (T6) |

## 6. Observability and operations

- Audit actions: `announcement.drafted`, `announcement.published`; T5 adds `announcement.deleted`.
- No metrics yet; the feed endpoint will expose pagination counts for operators when it lands.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Announcement readable outside its class | Privacy leak between families | Scope resolved in SQL from enrolments/links; matrix tests |
| Double mark-read writes two rows | Wrong unread badge | Unique constraint + conflict-ignore insert |
| Legacy `audience = "all"` rows leak drafts | Draft exposure | Filter is `published_at IS NOT NULL` and `class_id IS NULL` for legacy only |
| Body rendered as HTML | XSS | Vue text interpolation only; no `v-html` |

## 8. Rollout and rollback

Delivered in `feat/f003-spec-and-teaching-writes`; `0003` downgrade stamps unpublished rows (documented). Deferred tables arrive in later additive migrations and can be dropped by downgrading that revision.

## 9. Completion checklist

- [x] Write-path acceptance criteria pass.
- [x] Migration tested up/down/up.
- [x] `ruff` / `mypy` clean.
- [ ] `FR-ANN-003` … `007` delivered (T4–T6).
- [ ] Frontend feed and unread badge.
- [ ] `Task-List.md` moved to `Done`.
