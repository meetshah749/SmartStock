"""Declarative metadata without database connections or application settings."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
