"""default founder review_status to new

Revision ID: f1a2b3c4d5e6
Revises: e69bcc112bc0
Create Date: 2026-12-08 21:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, None] = "e69bcc112bc0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE founders SET review_status = 'new' WHERE review_status = 'pending'")
    with op.batch_alter_table("founders") as batch_op:
        batch_op.alter_column(
            "review_status",
            existing_type=sa.String(length=20),
            server_default="new",
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("founders") as batch_op:
        batch_op.alter_column(
            "review_status",
            existing_type=sa.String(length=20),
            server_default="pending",
            existing_nullable=False,
        )
    op.execute("UPDATE founders SET review_status = 'pending' WHERE review_status = 'new'")