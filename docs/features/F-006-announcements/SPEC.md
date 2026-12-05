# Feature Specification — F-006 Announcements: class targeting, publish, read/unread state

- **Status:** Review (targeted publish implemented; read state and feed UI outstanding)
- **Owner:** Project maintainer (student)
- **Related backlog item:** `F-006` in `Task-List.md`
- **Related ADRs:** [ADR-0005](../../adr/0005-role-model-and-teacher-onboarding.md)
- **Related requirements:** `FR-ANN-001` … `FR-ANN-007` in `docs/SRS.md` §4.4

## 1. Problem and objective

School notices are scattered across chat groups, so a parent cannot tell which notices apply to their child and which they have already read. F-006 gives a teacher a single publish action scoped to a class they teach, and gives students, parents and the teacher a class-targeted feed with per-user read state.

**Objective:** a teacher publishes (or drafts) an announcement for a taught class; only that class sees it; each user's read state is stored once per announcement and counting is idempotent.

## 2. Actors and permissions

| Actor | Can | Cannot |
|---|---|---|
| Teacher | Create a draft or published announcement for a class they teach; publish their own draft idempotently | Target a class they do not teach; publish a colleague's draft; target the whole school (no admin role) |
| Student | Read published announcements of their own class; mark one read (remainder) | Read drafts; read another class's feed |
| Parent | Read published announcements of each linked child's class, deduplicated (remainder) | Read drafts; read an unlinked child's class |
| Anonymous | — | Any endpoint (`401`) |

An identifier outside the caller's scope returns `404` with the same body as an unknown identifier.

## 3. User journeys

**J1 — Teacher publishes a notice.** The teacher of class 9-A posts «آزمون هفته آینده» with `publish: true`; the response is `201` with `published_at` and their own `author_id`. The same call against 9-B returns `404 class_not_found`.

**J2 — Draft then publish.** With `publish: false` the notice is stored with `published_at = null`; `POST /announcements/{id}/publish` stamps it once; a second call returns the same instant.

**J3 — Student sees the class feed.** The dashboard shows published announcements targeted at the student's class (and legacy whole-school rows) newest first.

**Failure paths.** No token → `401`. Parent token on a write → `403 forbidden`. Out-of-scope class → `404 class_not_found`. Out-of-scope announcement → `404 announcement_not_found`.

## 4. Scope

### In scope (this iteration — implemented)

- `POST /api/v1/announcements` with class targeting, title, body, publish flag.
- `POST /api/v1/announcements/{id}/publish` — idempotent and author-scoped.
- `class_id`, `author_id`, nullable `published_at` in migration `0003_learning_content`.
- `audit_log` rows `announcement.drafted` / `announcement.published`.
- Dashboard read model filters drafts (`published_at IS NOT NULL`).

### Out of scope (deferred, tracked here)

- Per-user read state table `announcement_reads` and idempotent mark-read (FR-ANN-003).
- Unread counter (FR-ANN-004).
- Parent deduplication across several children in the same class (FR-ANN-005).
- Delete/archive with retained audit (FR-ANN-006).
- Paginated feed endpoint with author, target and publication time (FR-ANN-007).
- Vue feed UI.

## 5. Functional requirements

| ID | Requirement | State |
|---|---|---|
| FR-ANN-001 | A teacher **shall** publish an announcement to a taught class; whole-school targeting is deferred. | Implemented (class only) |
| FR-ANN-002 | Drafts **shall** be visible only to their author; published announcements to the target class. | Implemented (API + dashboard) |
| FR-ANN-003 | Read state **shall** be per user and per announcement; marking read twice **shall** succeed unchanged. | Outstanding |
| FR-ANN-004 | An unread count **shall** count an announcement once even when two children share the class. | Outstanding |
| FR-ANN-005 | A parent **shall** see each linked child's class announcements deduplicated with the causing child/class. | Outstanding |
| FR-ANN-006 | A deleted or archived announcement **shall** disappear from users while its audit record remains. | Outstanding |
| FR-ANN-007 | The feed **shall** be newest first, paginated, with author, target and publication time in the school timezone. | Outstanding (dashboard shows 3 newest) |

## 6. Business rules and invariants

- **BR-1** Targeting is exactly one class; `audience = "class"` and `class_id` is required for new rows. Legacy rows with `audience ∈ {all, parent, student, teacher}` and `class_id = null` stay readable.
- **BR-2** `published_at IS NULL` means draft; publish never rewrites an existing instant and writes at most one audit row.
- **BR-3** The author must teach the target class (`teaching_assignments`), checked in SQL; the body's `class_id` is never trusted.
- **BR-4** Title 2–150 characters (whitespace-collapsed); body 1–5000 characters after trimming.
- **BR-5** Announcements are never hard-deleted by the application; deleting must not delete the audit record.

## 7. UX/API behavior

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| POST | `/api/v1/announcements` | teacher of the class | `201 AnnouncementRead` | 401, 403 `forbidden`, 404 `class_not_found` |
| POST | `/api/v1/announcements/{id}/publish` | teacher author | `200 AnnouncementRead` | 401, 403, 404 `announcement_not_found` |

```
AnnouncementCreate = { class_id, title, body, publish: bool=true }
AnnouncementRead   = { id, class_id|null, author_id|null, title, body, published_at|null }
```

Planned for the deferred work: `GET /api/v1/announcements` (paginated feed), `POST /api/v1/announcements/{id}/read`, `GET /api/v1/announcements/unread-count`.

## 8. Data impact

- `announcements.class_id` → `classes.id` (`ON DELETE CASCADE`) after F-003's `0004`; `author_id` → `users.id` (`ON DELETE SET NULL`); `published_at` nullable with an index.
- Deferred: `announcement_reads(id, announcement_id, user_id, read_at)` with unique `(announcement_id, user_id)`; soft-delete columns `deleted_at`/`archived_at`.
- Dashboard today shows at most 3 announcements per role; the feed endpoint is the full list.

## 9. Security and privacy

- Scope is resolved from `teaching_assignments` (writes) and enrolments/parent links (reads) in SQL.
- Out-of-scope and unknown ids return identical bodies; no existence oracle.
- Body text is free text and must be rendered escaped in the frontend; no HTML injection path.
- Audit metadata stores ids and target class only, never the body.

## 10. Edge cases

- **Legacy whole-school rows:** `audience = "all"`, `class_id = null`, visible to every signed-in role.
- **Announcement for a class the teacher lost:** publish returns `404 announcement_not_found` on the next request (scope is not cached).
- **Empty body after trim:** `422 validation_error`.
- **Publish twice:** same `published_at`, one audit row.
- **Class deleted:** announcements cascade; audit rows remain.
- **Two children, one class:** read state must count the notice once (deferred requirement).

## 11. Acceptance criteria

1. **Given** a teacher of 9-A, **when** they post an announcement for 9-A, **then** `201`, `published_at` set, `author_id` is theirs.
2. **Given** the same teacher, **when** they post for 9-B, **then** `404 class_not_found`.
3. **Given** a parent token, **when** they post, **then** `403 forbidden`.
4. **Given** a draft, **when** publish is called twice, **then** both are `200` with the same instant and one `announcement.published` audit row.
5. **Given** an unpublished announcement, **when** a student loads the dashboard, **then** it is absent.
6. **Given** a published announcement for a class, **when** a student of that class loads the dashboard, **then** it appears newest first.

## 12. Test strategy

- API/contract: `tests/test_teaching.py` (201, 403, 404 for a foreign class, author id, draft hidden).
- Deferred: read-state idempotency (double mark-read → one row), unread count with two children in one class, pagination ordering, soft-delete/audit retention, escaped-body rendering in the frontend.
- PostgreSQL: unique `(announcement_id, user_id)` behaviour when the read endpoints land.

## 13. Dependencies and open questions

- **Depends on:** F-002, F-003 (class scope).
- **Open:** Should unread state start at `published_at` (implicit unread until marked) or at first feed load? Current answer: implicit unread — no row means unread.

## 14. Definition of Ready

- [x] `Task-List.md` entry exists (F-006).
- [x] SRS requirements `FR-ANN-001` … `007` exist and are testable.
- [x] Write path and migration implemented with tests.
- [ ] Read/unread work scheduled.
- [x] `PLAN.md` covers delivered and remaining work.
