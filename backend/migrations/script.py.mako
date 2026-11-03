"""${message}"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
${imports if imports else ''}

# Revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: str | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    ${'pass' if not upgrades else upgrades}


def downgrade() -> None:
    ${'pass' if not downgrades else downgrades}
