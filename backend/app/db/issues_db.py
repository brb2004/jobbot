from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_db import Base


class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    repo: Mapped[str] = mapped_column(String(140), index=True)
    number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    labels: Mapped[list] = mapped_column(JSONB)
    skills: Mapped[list] = mapped_column(JSONB)
    core: Mapped[list] = mapped_column(JSONB)
    language: Mapped[str | None] = mapped_column(String(60))
    stars: Mapped[int] = mapped_column(Integer)
    comments: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
