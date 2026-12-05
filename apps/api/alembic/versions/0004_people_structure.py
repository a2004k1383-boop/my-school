"""School structure: academic years, classes, enrolments, links, assignments.

Renames the demo-shaped tables of ``0002_school_structure`` into the F-003
target model and backfills one active academic year:

* ``class_groups``  -> ``classes``  (+ academic year, homeroom teacher, nullable room)
* ``students``      -> ``enrolments`` (+ academic year, status, enrolled_on;
  ``guardian_user_id`` becomes a ``parent_links`` row)
* ``courses``       -> ``teaching_assignments`` (``teacher_id`` -> ``teacher_user_id``,
  ``room`` moves to ``lessons``/``classes``)

``downgrade()`` renames the tables back and reconstructs the legacy columns, but
it cannot restore values that were moved and later changed: ``courses.room`` is
recreated empty, and only the first parent link per student is written back to
``students.guardian_user_id``. Run it on a local copy only.

Revision ID: 0004_people_structure
Revises: 0003_learning_content
Create Date: 2026-12-05
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import date

import sqlalchemy as sa

from alembic import op

revision: str = "0004_people_structure"
down_revision: str | None = "0003_learning_content"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

DEMO_YEAR_TITLE = "۱۴۰۴–۱۴۰۵"
DEMO_YEAR_STARTS = date(2025, 9, 23)
DEMO_YEAR_ENDS = date(2026, 6, 20)


def _execute(sql: str, **params: object) -> None:
    op.get_bind().execute(sa.text(sql), params)


def upgrade() -> None:
    year_id = uuid.uuid4()

    op.create_table(
        "academic_years",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=20), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_academic_years"),
        sa.UniqueConstraint("title", name="uq_academic_years_title"),
    )
    op.create_index("ix_academic_years_starts_on", "academic_years", ["starts_on"])
    op.create_index("ix_academic_years_status", "academic_years", ["status"])
    # PostgreSQL gets a real partial unique index; SQLite has no partial index
    # support here, so the application guard in `people_service` mirrors it.
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE UNIQUE INDEX uq_academic_years_active "
            "ON academic_years (status) WHERE status = 'active'"
        )

    op.create_table(
        "periods",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.String(length=5), nullable=False),
        sa.Column("ends_at", sa.String(length=5), nullable=False),
        sa.CheckConstraint("number between 1 and 8", name="ck_periods_number"),
        sa.CheckConstraint("starts_at < ends_at", name="ck_periods_times"),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_years.id"],
            name="fk_periods_academic_year_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_periods"),
        sa.UniqueConstraint("academic_year_id", "number", name="uq_periods_year_number"),
    )
    op.create_index("ix_periods_academic_year_id", "periods", ["academic_year_id"])

    op.create_table(
        "parent_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("parent_user_id", sa.Uuid(), nullable=False),
        sa.Column("student_user_id", sa.Uuid(), nullable=False),
        sa.Column("relationship", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "relationship in ('mother', 'father', 'guardian')",
            name="ck_parent_links_relationship",
        ),
        sa.ForeignKeyConstraint(
            ["parent_user_id"],
            ["users.id"],
            name="fk_parent_links_parent_user_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_user_id"],
            ["users.id"],
            name="fk_parent_links_student_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_parent_links"),
        sa.UniqueConstraint(
            "parent_user_id", "student_user_id", name="uq_parent_links_pair"
        ),
    )
    op.create_index("ix_parent_links_parent_user_id", "parent_links", ["parent_user_id"])
    op.create_index("ix_parent_links_student_user_id", "parent_links", ["student_user_id"])

    # --- backfill the active year before the FKs become mandatory -------------
    _execute(
        "INSERT INTO academic_years (id, title, starts_on, ends_on, status) "
        "VALUES (:id, :title, :starts_on, :ends_on, 'active')",
        id=year_id.hex,
        title=DEMO_YEAR_TITLE,
        starts_on=DEMO_YEAR_STARTS.isoformat(),
        ends_on=DEMO_YEAR_ENDS.isoformat(),
    )

    # --- rename the demo tables; SQLite rewrites inbound FKs automatically ----
    op.rename_table("class_groups", "classes")
    op.rename_table("students", "enrolments")
    op.rename_table("courses", "teaching_assignments")

    # --- classes: academic year, homeroom teacher, nullable room --------------
    with op.batch_alter_table("classes") as batch:
        batch.add_column(sa.Column("academic_year_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("homeroom_teacher_id", sa.Uuid(), nullable=True))
        batch.alter_column(
            "room",
            existing_type=sa.String(length=30),
            nullable=True,
            existing_nullable=False,
        )
        batch.drop_constraint("uq_class_groups_name", type_="unique")
        batch.create_foreign_key(
            "fk_classes_academic_year_id",
            "academic_years",
            ["academic_year_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch.create_foreign_key(
            "fk_classes_homeroom_teacher_id",
            "users",
            ["homeroom_teacher_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_unique_constraint("uq_classes_year_name", ["academic_year_id", "name"])
        batch.create_check_constraint(
            "ck_classes_grade_level", "grade_level between 1 and 12"
        )

    op.create_index("ix_classes_academic_year_id", "classes", ["academic_year_id"])
    op.create_index("ix_classes_homeroom_teacher_id", "classes", ["homeroom_teacher_id"])

    # --- enrolments: student user, year, status, enrolled_on ------------------
    with op.batch_alter_table("enrolments") as batch:
        batch.alter_column(
            "user_id",
            new_column_name="student_user_id",
            existing_type=sa.Uuid(),
            existing_nullable=False,
        )
        batch.add_column(sa.Column("academic_year_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("enrolled_on", sa.Date(), nullable=True))
        batch.add_column(
            sa.Column(
                "status", sa.String(length=16), nullable=False, server_default="active"
            )
        )
        batch.drop_constraint("uq_students_user_id", type_="unique")
        batch.drop_constraint("uq_students_student_no", type_="unique")
        batch.create_foreign_key(
            "fk_enrolments_student_user_id",
            "users",
            ["student_user_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch.create_foreign_key(
            "fk_enrolments_academic_year_id",
            "academic_years",
            ["academic_year_id"],
            ["id"],
            ondelete="CASCADE",
        )
    # The unique constraints and the status check are added after the column
    # drop below: SQLite batch mode loses a unique constraint when the same
    # recreation also removes a column, so they are created in a final batch.

    op.create_index("ix_enrolments_student_user_id", "enrolments", ["student_user_id"])
    op.create_index("ix_enrolments_academic_year_id", "enrolments", ["academic_year_id"])

    # --- teaching assignments: teacher column, no room ------------------------
    with op.batch_alter_table("teaching_assignments") as batch:
        batch.alter_column(
            "teacher_id",
            new_column_name="teacher_user_id",
            existing_type=sa.Uuid(),
            existing_nullable=False,
        )
        batch.drop_column("room")
        batch.drop_constraint("uq_courses_class_subject", type_="unique")
        batch.create_unique_constraint(
            "uq_teaching_assignments_class_subject", ["class_id", "subject_id"]
        )

    # --- backfill the structure from the legacy rows --------------------------
    _execute(
        "UPDATE classes SET academic_year_id = :year WHERE academic_year_id IS NULL",
        year=year_id.hex,
    )
    _execute(
        "UPDATE enrolments SET academic_year_id = :year, "
        "enrolled_on = :enrolled_on WHERE academic_year_id IS NULL",
        year=year_id.hex,
        enrolled_on=DEMO_YEAR_STARTS.isoformat(),
    )

    links = op.get_bind().execute(
        sa.text(
            "SELECT id, student_user_id, guardian_user_id FROM enrolments "
            "WHERE guardian_user_id IS NOT NULL"
        )
    ).fetchall()
    for _enrolment_id, student_user_id, guardian_user_id in links:
        _execute(
            "INSERT INTO parent_links "
            "(id, parent_user_id, student_user_id, relationship, created_at) "
            "VALUES (:id, :parent, :student, 'guardian', CURRENT_TIMESTAMP)",
            id=uuid.uuid4().hex,
            parent=guardian_user_id,
            student=student_user_id,
        )

    # The legacy guardian index follows the renamed table; drop it before the
    # column goes away, otherwise batch mode recreates it after the drop.
    op.drop_index("ix_students_guardian_user_id", table_name="enrolments")

    # --- tighten the backfilled columns now that every row has a value --------
    with op.batch_alter_table("classes") as batch:
        batch.alter_column(
            "academic_year_id",
            existing_type=sa.Uuid(),
            nullable=False,
            existing_nullable=True,
        )

    with op.batch_alter_table("enrolments") as batch:
        batch.alter_column(
            "academic_year_id",
            existing_type=sa.Uuid(),
            nullable=False,
            existing_nullable=True,
        )
        batch.alter_column(
            "enrolled_on",
            existing_type=sa.Date(),
            nullable=False,
            existing_nullable=True,
        )
        batch.drop_column("guardian_user_id")

    with op.batch_alter_table("enrolments") as batch:
        batch.create_unique_constraint(
            "uq_enrolments_student_year", ["student_user_id", "academic_year_id"]
        )
        batch.create_unique_constraint(
            "uq_enrolments_year_student_no", ["academic_year_id", "student_no"]
        )
        batch.create_check_constraint(
            "ck_enrolments_status", "status in ('active', 'left')"
        )


def downgrade() -> None:
    """Undo the rename-and-extend step, keeping the data that still fits.

    ``courses.room`` is recreated empty. Only the first linked parent per
    student is written back to ``students.guardian_user_id``; extra links and
    the academic-year rows are dropped.
    """
    _execute("UPDATE classes SET room = '' WHERE room IS NULL")

    with op.batch_alter_table("enrolments") as batch:
        batch.add_column(sa.Column("guardian_user_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_students_guardian_user_id",
            "users",
            ["guardian_user_id"],
            ["id"],
            ondelete="SET NULL",
        )

    _execute(
        "UPDATE enrolments SET guardian_user_id = ("
        "SELECT student_user_id FROM parent_links "
        "WHERE parent_links.student_user_id = enrolments.student_user_id "
        "ORDER BY created_at LIMIT 1)"
    )

    op.drop_index("ix_enrolments_student_user_id", table_name="enrolments")
    op.drop_index("ix_enrolments_academic_year_id", table_name="enrolments")

    with op.batch_alter_table("enrolments") as batch:
        batch.drop_constraint("ck_enrolments_status", type_="check")
        batch.drop_constraint("uq_enrolments_year_student_no", type_="unique")
        batch.drop_constraint("uq_enrolments_student_year", type_="unique")
        batch.drop_column("status")
        batch.drop_column("enrolled_on")
        batch.drop_column("academic_year_id")
        batch.alter_column(
            "student_user_id",
            new_column_name="user_id",
            existing_type=sa.Uuid(),
            existing_nullable=False,
        )
        batch.create_unique_constraint("uq_students_user_id", ["user_id"])
        batch.create_unique_constraint("uq_students_student_no", ["student_no"])

    op.create_index(
        "ix_students_guardian_user_id", "enrolments", ["guardian_user_id"]
    )

    op.drop_index("ix_classes_homeroom_teacher_id", table_name="classes")
    op.drop_index("ix_classes_academic_year_id", table_name="classes")

    with op.batch_alter_table("classes") as batch:
        batch.drop_constraint("ck_classes_grade_level", type_="check")
        batch.drop_constraint("uq_classes_year_name", type_="unique")
        batch.drop_column("homeroom_teacher_id")
        batch.drop_column("academic_year_id")
        batch.alter_column(
            "room",
            existing_type=sa.String(length=30),
            nullable=False,
            existing_nullable=True,
        )
        batch.create_unique_constraint("uq_class_groups_name", ["name"])

    with op.batch_alter_table("teaching_assignments") as batch:
        batch.drop_constraint("uq_teaching_assignments_class_subject", type_="unique")
        batch.add_column(
            sa.Column(
                "room", sa.String(length=30), nullable=False, server_default=""
            )
        )
        batch.alter_column(
            "teacher_user_id",
            new_column_name="teacher_id",
            existing_type=sa.Uuid(),
            existing_nullable=False,
        )
        batch.create_unique_constraint("uq_courses_class_subject", ["class_id", "subject_id"])

    op.rename_table("teaching_assignments", "courses")
    op.rename_table("enrolments", "students")
    op.rename_table("classes", "class_groups")

    op.drop_table("parent_links")
    op.drop_table("periods")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS uq_academic_years_active")
    op.drop_table("academic_years")
