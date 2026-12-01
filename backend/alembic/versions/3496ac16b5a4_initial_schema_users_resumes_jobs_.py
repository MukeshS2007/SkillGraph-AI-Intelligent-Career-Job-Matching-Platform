"""Initial schema: users, resumes, jobs, matches, roadmaps

Revision ID: 3496ac16b5a4
Revises: 
Create Date: 2026-11-30 23:11:16.352598

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3496ac16b5a4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Users Table
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=150), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_users_id', 'users', ['id'], unique=False)
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # 2. Resumes Table
    op.create_table(
        'resumes',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=512), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('parsed_skills', sa.JSON(), nullable=False),
        sa.Column('metadata_json', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_resumes_id', 'resumes', ['id'], unique=False)
    op.create_index('ix_resumes_user_id', 'resumes', ['user_id'], unique=False)

    # 3. Job Descriptions Table
    op.create_table(
        'job_descriptions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('company', sa.String(length=255), nullable=True),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('required_skills', sa.JSON(), nullable=False),
        sa.Column('dense_embedding', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_job_descriptions_id', 'job_descriptions', ['id'], unique=False)
    op.create_index('ix_job_descriptions_user_id', 'job_descriptions', ['user_id'], unique=False)

    # 4. Match Analyses Table
    op.create_table(
        'match_analyses',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('resume_id', sa.String(length=36), nullable=False),
        sa.Column('job_id', sa.String(length=36), nullable=False),
        sa.Column('overall_score', sa.Float(), nullable=False),
        sa.Column('skill_coverage_score', sa.Float(), nullable=False),
        sa.Column('semantic_similarity', sa.Float(), nullable=False),
        sa.Column('tfidf_similarity', sa.Float(), nullable=False),
        sa.Column('matched_skills_json', sa.JSON(), nullable=False),
        sa.Column('missing_skills_json', sa.JSON(), nullable=False),
        sa.Column('category_scores_json', sa.JSON(), nullable=False),
        sa.Column('report_json', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['job_id'], ['job_descriptions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_match_analyses_id', 'match_analyses', ['id'], unique=False)
    op.create_index('ix_match_analyses_user_id', 'match_analyses', ['user_id'], unique=False)
    op.create_index('ix_match_analyses_resume_id', 'match_analyses', ['resume_id'], unique=False)
    op.create_index('ix_match_analyses_job_id', 'match_analyses', ['job_id'], unique=False)
    op.create_index('idx_matches_user_created', 'match_analyses', ['user_id', 'created_at'], unique=False)

    # 5. Learning Roadmaps Table
    op.create_table(
        'learning_roadmaps',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('match_id', sa.String(length=36), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('target_role', sa.String(length=255), nullable=False),
        sa.Column('total_skills', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('completed_skills', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('total_estimated_hours', sa.Float(), nullable=False, server_default=sa.text('0.0')),
        sa.Column('completed_hours', sa.Float(), nullable=False, server_default=sa.text('0.0')),
        sa.Column('completion_percentage', sa.Float(), nullable=False, server_default=sa.text('0.0')),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='NOT_STARTED'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['match_id'], ['match_analyses.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_learning_roadmaps_id', 'learning_roadmaps', ['id'], unique=False)
    op.create_index('ix_learning_roadmaps_user_id', 'learning_roadmaps', ['user_id'], unique=False)
    op.create_index('ix_learning_roadmaps_match_id', 'learning_roadmaps', ['match_id'], unique=False)
    op.create_index('idx_roadmaps_user_created', 'learning_roadmaps', ['user_id', 'created_at'], unique=False)

    # 6. Roadmap Milestones Table
    op.create_table(
        'roadmap_milestones',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('roadmap_id', sa.String(length=36), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('skill_name', sa.String(length=100), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('priority', sa.String(length=20), nullable=False),
        sa.Column('difficulty_level', sa.String(length=50), nullable=False),
        sa.Column('estimated_hours', sa.Float(), nullable=False),
        sa.Column('why_recommended', sa.Text(), nullable=False),
        sa.Column('prerequisites_json', sa.JSON(), nullable=False),
        sa.Column('resources_json', sa.JSON(), nullable=False),
        sa.Column('project_json', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='NOT_STARTED'),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['roadmap_id'], ['learning_roadmaps.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_roadmap_milestones_id', 'roadmap_milestones', ['id'], unique=False)
    op.create_index('ix_roadmap_milestones_roadmap_id', 'roadmap_milestones', ['roadmap_id'], unique=False)
    op.create_index('idx_milestones_roadmap_order', 'roadmap_milestones', ['roadmap_id', 'order_index'], unique=False)


def downgrade() -> None:
    op.drop_table('roadmap_milestones')
    op.drop_table('learning_roadmaps')
    op.drop_table('match_analyses')
    op.drop_table('job_descriptions')
    op.drop_table('resumes')
    op.drop_table('users')
