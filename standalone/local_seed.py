"""Initialize only the isolated Compose database with the public benchmark."""
import asyncio
import json
from pathlib import Path

from sqlalchemy import select

from app.core.db_core import SessionLocal, engine
from app.db.models_db import Job
from app.services.skills_services import default_tagger


async def seed():
    if engine.url.host != "db" or engine.url.database != "skillfit_preview":
        raise RuntimeError("Expected the standalone database")
    async with SessionLocal() as session:
        if await session.scalar(select(Job.id).limit(1)):
            return
        for line in Path("jobs.jsonl").read_text().splitlines():
            row = json.loads(line)
            skills = set(row["skills"]).union(*row["options"])
            bullets = sorted(skills)
            if row["years"] is not None:
                bullets.append(f"{row['years']} years of experience")
            session.add(Job(title=row["title"], board=row["co"][:100],
                            external_id=row["url"].rsplit("/",1)[-1], url=row["url"],
                            skills=sorted(skills), requirements=bullets,
                            skills_version=default_tagger().version))
        await session.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
