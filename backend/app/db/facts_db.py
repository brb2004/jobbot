import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, SmallInteger, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_db import Base


class JobFact(Base):
    __tablename__ = "job_facts"
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE", name="fk_job_facts_job_id"),
        primary_key=True,
    )
    min_years: Mapped[int | None] = mapped_column(SmallInteger)
    level: Mapped[str] = mapped_column(String(12))
    degree_required: Mapped[bool] = mapped_column(Boolean)
    workplace: Mapped[str] = mapped_column(String(10))
    remote_countries: Mapped[list] = mapped_column(JSONB)
    evidence: Mapped[list] = mapped_column(JSONB)
    invented: Mapped[int] = mapped_column(SmallInteger)
    model: Mapped[str] = mapped_column(String(40))
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
