from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base for all ORM models; provides ``metadata`` for Alembic autogenerate."""
