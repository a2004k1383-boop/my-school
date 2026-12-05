"""Draft and publish state for assignments, announcements, and grades.

Revision ID: 0003_learning_content
Revises: 0002_school_structure
Create Date: 2026-12-05
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_learning_content"
down_revision: str | None = "0002_school_structure"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # --- assignments: body text and draft/published state -------------------
    with op.batch_alter_table("assignments") as batch:
        batch.add_column(sa.Column("description", sa.Text(), nullable=True))
        batch.alter_column(
            "published_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=True,
            existing_nullable=False,
        )
        batch.create_index("ix_assignments_published_at", ["published_at"])

    # --- announcements: class targeting, author, draft/published state ------
    with op.batch_alter_table("announcements") as batch:
        batch.add_column(
            sa.Column(
                "class_id",
                sa.Uuid(),
                sa.ForeignKey(
                    "class_groups.id",
                    name="fk_announcements_class_id",
                    ondelete="CASCADE",
                ),
                nullable=True,
            )
        )
        batch.add_column(
            sa.Column(
                "author_id",
                sa.Uuid(),
                sa.ForeignKey("users.id", name="fk_announcements_author_id", ondelete="SET NULL"),
                nullable=True,
            )
        )
        batch.alter_column(
            "published_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=True,
            existing_nullable=False,
        )
        batch.create_index("ix_announcements_class_id", ["class_id"])
        batch.create_index("ix_announcements_author_id", ["author_id"])
        batch.create_index("ix_announcements_published_at", ["published_at"])

    # --- grades: assessment metadata, author, draft/published state ---------
    with op.batch_alter_table("grades") as batch:
        batch.add_column(sa.Column("title", sa.String(length=150), nullable=True))
        batch.add_column(
            sa.Column("weight", sa.Numeric(4, 2), nullable=False, server_default="1")
        )
        batch.add_column(sa.Column("assessment_on", sa.Date(), nullable=True))
        batch.add_column(
            sa.Column(
                "recorded_by",
                sa.Uuid(),
                sa.ForeignKey("users.id", name="fk_grades_recorded_by", ondelete="SET NULL"),
                nullable=True,
            )
        )
        batch.add_column(sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_index("ix_grades_recorded_by", ["recorded_by"])
        batch.create_index("ix_grades_published_at", ["published_at"])


def downgrade() -> None:
    """Remove the columns added in ``upgrade``.

    ``published_at`` returns to ``NOT NULL``; rows still unpublished are stamped
    with the current instant so the reverse migration cannot fail. The original
    publish times of those rows are not recoverable, which is safe because a
    downgrade is only used on local databases.
    """
    op.execute("UPDATE assignments SET published_at = CURRENT_TIMESTAMP WHERE published_at IS NULL")
    op.execute(
        "UPDATE announcements SET published_at = CURRENT_TIMESTAMP WHERE published_at IS NULL"
    )

    with op.batch_alter_table("grades") as batch:
        batch.drop_index("ix_grades_published_at")
        batch.drop_index("ix_grades_recorded_by")
        batch.drop_column("published_at")
        batch.drop_column("recorded_by")
        batch.drop_column("assessment_on")
        batch.drop_column("weight")
        batch.drop_column("title")

    with op.batch_alter_table("announcements") as batch:
        batch.drop_index("ix_announcements_published_at")
        batch.drop_index("ix_announcements_author_id")
        batch.drop_index("ix_announcements_class_id")
        batch.alter_column(
            "published_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            existing_nullable=True,
        )
        batch.drop_column("author_id")
        batch.drop_column("class_id")

    with op.batch_alter_table("assignments") as batch:
        batch.drop_index("ix_assignments_published_at")
        batch.alter_column(
            "published_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            existing_nullable=True,
        )
        batch.drop_column("description")
