# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows `0.x` while the product is a course project.

## [Unreleased]

### Added

- Repository foundation: monorepo layout, configuration, health endpoint, CI workflow (F-001).
- Identity module: registration for parents/students, invite-code registration for teachers, login, refresh-token rotation with reuse detection, logout, `/auth/me` (F-002).
- Persian RTL login and registration pages with accessible validation and error mapping.
- Role dashboards for parent, student, and teacher reading one relationship-scoped `GET /api/v1/dashboard` summary.
- School structure tables backing the dashboards: classes, subjects, courses, students, grades, assignments, submissions, lessons, announcements, attendance (demo seed).
- Teacher write path for assignments (F-005): `POST /api/v1/assignments` with an end-of-local-day due instant in the school timezone, draft/published state, and idempotent `POST /api/v1/assignments/{id}/publish`.
- Class-targeted announcements (F-006): `POST /api/v1/announcements` restricted to a class the teacher teaches, with draft/published state and idempotent publish.
- Grade recording (F-007): `POST /api/v1/grades` with `0 ≤ value ≤ scale`, weight, assessment date, draft/published state, and an `audit_log` entry carrying the previous and new value.
- Feature documentation for F-003 (school structure SPEC and implementation PLAN) in `docs/features/F-003-school-structure/`.
- Engineering governance: `AGENTS.md`, `Task-List.md`, SRS, architecture, roadmap, ADRs 0001–0005, feature SPEC/PLAN templates.

### Changed

- The role dashboards now hide unpublished assignments, announcements, and grades; drafts are visible to their author only.
- Dashboard hand-built timezone helpers use the shared calendar module.

### Fixed

- Web test suite failed with `undefined is not an object (evaluating 'z.string')` under Bun; Vitest now inlines `zod` so the named `z` export resolves on every runtime.
- Lint line-length violations in the dashboard service, the school-structure migration, and the demo seed.

## [0.1.0] — 2026-11-19

First tagged release: F-001 + F-002 complete, CI green, demo script ready.
