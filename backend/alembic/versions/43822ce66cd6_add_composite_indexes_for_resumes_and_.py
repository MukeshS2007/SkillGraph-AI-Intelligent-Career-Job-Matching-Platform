"""add composite indexes for resumes and jobs

Revision ID: 43822ce66cd6
Revises: 3496ac16b5a4
Create Date: 2026-12-01 11:20:45.333128

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '43822ce66cd6'
down_revision: Union[str, Sequence[str], None] = '3496ac16b5a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with composite (user_id, created_at) indexes."""
    op.create_index("idx_resumes_user_created", "resumes", ["user_id", "created_at"], unique=False)
    op.create_index("idx_jobs_user_created", "job_descriptions", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("idx_jobs_user_created", table_name="job_descriptions")
    op.drop_index("idx_resumes_user_created", table_name="resumes")
