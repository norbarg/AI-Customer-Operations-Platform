"""add knowledge domain to documents

Revision ID: 18898098b6eb
Revises: c18ab11e07c7
Create Date: 2026-12-19 15:39:05.190861

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "18898098b6eb"
down_revision: str | Sequence[str] | None = "c18ab11e07c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column(
            "knowledge_domain",
            sa.String(length=50),
            nullable=False,
            server_default="general",
        ),
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'refund'
        WHERE title = 'Refund Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'billing'
        WHERE title = 'Subscription and Billing Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'support'
        WHERE title = 'Support and SLA Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'equipment'
        WHERE title = 'Equipment Return Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'security'
        WHERE title = 'Account Security Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'data_governance'
        WHERE title = 'Data Export and Retention Policy'
        """
    )

    op.execute(
        """
        UPDATE documents
        SET knowledge_domain = 'incident'
        WHERE title = 'Incident Communication Policy'
        """
    )


def downgrade() -> None:
    op.drop_column(
        "documents",
        "knowledge_domain",
    )
