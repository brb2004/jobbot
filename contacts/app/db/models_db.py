from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Company(Base):
    __tablename__ = "companies"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    website: Mapped[str | None] = mapped_column(String(300))
    cik: Mapped[str | None] = mapped_column(String(12))
    accession: Mapped[str | None] = mapped_column(String(25))
    read_accession: Mapped[str | None] = mapped_column(String(25))
    emails: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    topics: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    website_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Person(Base):
    __tablename__ = "people"
    __table_args__ = (UniqueConstraint("company_key", "name", "source"),)
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    company_key: Mapped[str] = mapped_column(ForeignKey("companies.key", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(40))
    source_url: Mapped[str] = mapped_column(String(400))
    profile_url: Mapped[str | None] = mapped_column(String(300))
    found_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
