"""add_recovery_actions

Revision ID: 0002_add_recovery_actions
Revises: 0001_initial_schema
Create Date: 2026-09-03 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0002_add_recovery_actions'
down_revision: Union[str, None] = '0001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create recovery_actions table (simplified version compatible with both SQLite and PostgreSQL)
    op.create_table(
        'recovery_actions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('payment_id', sa.Uuid(), nullable=False),
        sa.Column('customer_id', sa.Uuid(), nullable=True),
        sa.Column('action_type', sa.String(length=50), nullable=False),
        sa.Column('recovery_probability', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('confidence', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('policy_verdict', sa.String(length=50), nullable=True),
        sa.Column('violated_rules', sa.JSON(), nullable=True),
        sa.Column('execution_status', sa.String(length=50), nullable=False),
        sa.Column('execution_mode', sa.String(length=50), nullable=False),
        sa.Column('outcome', sa.String(length=50), nullable=True),
        sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('expected_recoverable_revenue', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('recommended_delay_seconds', sa.Integer(), nullable=True),
        sa.Column('executed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('reasoning_steps', sa.JSON(), nullable=True),
        sa.Column('ml_model_version', sa.String(length=100), nullable=True),
        sa.Column('agent_version', sa.String(length=100), nullable=True),
        sa.Column('policy_version', sa.String(length=100), nullable=True),
        sa.Column('error_detail', sa.Text(), nullable=True),
        sa.Column('metadata_fields', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['payment_id'], ['payments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('ix_recovery_actions_payment_status', 'recovery_actions', ['payment_id', 'execution_status'])
    op.create_index('ix_recovery_actions_action_type_status', 'recovery_actions', ['action_type', 'execution_status'])
    op.create_index('ix_recovery_actions_created_at', 'recovery_actions', ['created_at'])
    op.create_index('ix_recovery_actions_customer_id', 'recovery_actions', ['customer_id'])
    op.create_index('ix_recovery_actions_action_type', 'recovery_actions', ['action_type'])
    op.create_index('ix_recovery_actions_execution_status', 'recovery_actions', ['execution_status'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_recovery_actions_execution_status', table_name='recovery_actions')
    op.drop_index('ix_recovery_actions_action_type', table_name='recovery_actions')
    op.drop_index('ix_recovery_actions_customer_id', table_name='recovery_actions')
    op.drop_index('ix_recovery_actions_created_at', table_name='recovery_actions')
    op.drop_index('ix_recovery_actions_action_type_status', table_name='recovery_actions')
    op.drop_index('ix_recovery_actions_payment_status', table_name='recovery_actions')
    
    # Drop table
    op.drop_table('recovery_actions')