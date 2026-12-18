"""ORM models. IDs are app-generated UUIDv7 stored as TEXT; timestamps are UTC (ADR-0005)."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
