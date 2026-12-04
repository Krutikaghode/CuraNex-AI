"""sign-up no longer needs email verification

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-04 06:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Accounts that signed up but never entered their code can sign in now.
    op.execute(sa.text("UPDATE users SET email_verified = :yes").bindparams(yes=True))


def downgrade() -> None:
    # Nothing to undo: we can't tell which accounts were unverified before.
    pass
