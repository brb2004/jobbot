from datetime import datetime

from sqlalchemy import DateTime, SmallInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_db import Base


class Startup(Base):
    __tablename__ = "startups"
    board: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    batch: Mapped[str | None] = mapped_column(String(12))
    team_size: Mapped[int | None] = mapped_column(SmallInteger)
    one_liner: Mapped[str | None] = mapped_column(String(300))
    yc_slug: Mapped[str | None] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
