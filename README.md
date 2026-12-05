# «مدرسه من» — My School

> One place for everything a family needs from school: timetable, assignments, announcements, and grades — instead of paper notes, scattered chat groups, and phone calls.

[![CI](https://github.com/a2004k1383-boop/my-school/actions/workflows/ci.yml/badge.svg)](https://github.com/a2004k1383-boop/my-school/actions/workflows/ci.yml)
[![Vue 3](https://img.shields.io/badge/Vue-3-42b883)](https://vuejs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.x-009688)](https://fastapi.tiangolo.com)

Repository: <https://github.com/a2004k1383-boop/my-school>

## What it is

A school communication platform with three roles:

| Role | Persian | Sees |
|---|---|---|
| Parent | والد | Their children's week: assignments, announcements, grades |
| Student | دانش‌آموز | Their own timetable, assignments, announcements, grades |
| Teacher | معلم | The classes they teach: publish assignments and announcements, record grades |

The repository is built as a course project in software engineering: it demonstrates requirements engineering, architectural decision records, TDD, and a documented delivery process.

## Status

| Milestone | Scope | Status |
|---|---|---|
| M0 | Repository foundation (F-001) | ✅ |
| M1 | Identity: registration + login (F-002) | ✅ |
| M2 | School structure, timetable, assignments (F-003…F-005) | 🚧 F-003 backend done (`/people/*`, migration `0004`, provisioning); assignment write path done |
| M3 | Announcements, grades (F-006, F-007) | 🚧 Announcement publishing and grade recording done |
| M4 | Messaging, notifications, production readiness | Planned |

Current deliverable: **login and registration pages** for the three roles, **role-aware dashboards** fed by real school data, and the teacher write path — create/publish an assignment, publish a class announcement, and record a grade with an audit entry.

## Screenshots

| Login | Registration |
|---|---|
| ![Login page](docs/screenshots/login.png) | ![Registration page](docs/screenshots/register.png) |

![API documentation](docs/screenshots/api-docs.png)

## Tech stack

- **Frontend:** Vue 3 (`<script setup>`, TypeScript), Vite, Vue Router, Pinia, Vitest — Persian/RTL, Vazirmatn.
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.x (async), Alembic, Argon2id, PyJWT, slowapi.
- **Data:** SQLite for local development and tests, PostgreSQL 16 in CI and production.
- **Quality:** ruff, mypy, ESLint, Prettier, pytest, Vitest, GitHub Actions.

## Repository layout

```
my-school/
├── AGENTS.md                 # engineering rules for humans and AI agents
├── Task-List.md              # feature ledger: every feature is registered before it is built
├── docs/
│   ├── SRS.md                # software requirements specification
│   ├── ARCHITECTURE.md       # system architecture and boundaries
│   ├── ROADMAP.md            # phased delivery plan
│   ├── adr/                  # architecture decision records
│   ├── features/             # SPEC + PLAN per feature
│   ├── runbooks/             # local development, operations
│   └── submission/           # course submission pack
├── apps/
│   ├── api/                  # FastAPI service
│   └── web/                  # Vue 3 SPA
└── .github/workflows/        # CI
```

## Quickstart

Prerequisites: Python ≥ 3.12, [uv](https://docs.astral.sh/uv/), Node ≥ 20, pnpm ≥ 9.

```bash
# 1) API
cd apps/api
cp .env.example .env          # Windows: copy .env.example .env
uv sync
uv run alembic upgrade head
uv run python scripts/seed_demo.py       # optional demo users
uv run uvicorn app.main:app --reload --port 8000

# 2) Web (new terminal, repository root)
pnpm install
pnpm dev:web                  # http://127.0.0.1:5173
```

API documentation: <http://127.0.0.1:8000/docs>

Teacher write endpoints (bearer token of a `teacher` account; the target course must be one the teacher teaches):

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/assignments` | Create a draft or published assignment; `due_on` is a local school day and is stored as the end of that day in UTC |
| POST | `/api/v1/assignments/{id}/publish` | Publish a draft assignment (idempotent) |
| POST | `/api/v1/announcements` | Publish or draft an announcement for a taught class |
| POST | `/api/v1/announcements/{id}/publish` | Publish a draft announcement (idempotent) |
| POST | `/api/v1/grades` | Record or update a grade, validated against its scale, and write an audit entry |

Relationship-scoped reads (F-003; scope always comes from stored relationships, never from a client id):

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/people/structure` | Active academic year, periods and the caller's scope summary |
| GET | `/api/v1/people/me/children` | Parent: linked children with class and homeroom teacher |
| GET | `/api/v1/people/me/classes` | Teacher: taught and homeroom classes with subjects |
| GET | `/api/v1/people/classes/{id}/students` | Teacher: roster (name and student number only) |
| GET | `/api/v1/people/students/{id}` | Class and subjects of a student in the caller's scope |

Structure is provisioned from a JSON file (validated first, applied in one transaction, idempotent, audited):

```bash
cd apps/api
uv run python scripts/provision_structure.py scripts/fixtures/structure.demo.json          # apply
uv run python scripts/provision_structure.py scripts/fixtures/structure.demo.json --dry-run  # validate only
```

Demo accounts (after seeding): `parent@demo.example.com`, `student@demo.example.com`, `teacher@demo.example.com` — password `Demo1234`. Demo seeding refuses to run when `APP_ENV=production`.

## Quality gates

```bash
pnpm verify        # backend lint/type/tests + frontend lint/type/tests/build
```

## Documentation

Start with [`AGENTS.md`](AGENTS.md) (rules), [`Task-List.md`](Task-List.md) (what is planned), then:

- Requirements: [`docs/SRS.md`](docs/SRS.md)
- Architecture: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Decisions: [`docs/adr/`](docs/adr)
- Feature specs: [`docs/features/`](docs/features)

Every feature follows the same path: `Task-List.md` entry → `SPEC.md` → `PLAN.md` → TDD implementation → tests green → docs updated.

## Contributing

1. Pick a `Ready` item from `Task-List.md`.
2. Read its `SPEC.md` and `PLAN.md`.
3. Write the failing test first.
4. Keep the docs and the code in the same commit.

## License

Coursework — all rights reserved. No open-source license is granted unless stated otherwise.
