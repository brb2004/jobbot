import os
from datetime import date

import asyncpg
import httpx
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.models_db import Funding
from app.ingest.share_ingest import share
from app.services import contacts_client
from app.services.run_provision import provision, share_views
from tests.test_funded_matches import _setup

PROBE = "contacts_probe"
PASSWORD = "probepassword0123456789abcd"


def _fake(seen: list):
    def answer(r: httpx.Request) -> httpx.Response:
        seen.append((r.method, r.url.path, r.headers.get("authorization")))
        if r.method == "PUT":
            return httpx.Response(204)
        keys = r.url.params["companies"].split(",")
        return httpx.Response(200, json={k: [{"name": "Jane Doe", "role": "CEO"}] for k in keys})

    return httpx.AsyncClient(
        base_url="http://contacts",
        headers={"Authorization": "Bearer t"},
        transport=httpx.MockTransport(answer),
    )


async def test_without_a_contacts_address_nothing_is_sent():
    assert await contacts_client.track("x", {"name": "X"}) is False
    assert await contacts_client.people(["x"]) == {}


async def test_a_down_contacts_service_gives_no_people_instead_of_an_error():
    client = httpx.AsyncClient(
        base_url="http://contacts", transport=httpx.MockTransport(lambda r: httpx.Response(503))
    )
    assert await contacts_client.people(["a"], client) == {}
    assert await contacts_client.track("a", {"name": "A"}, client) is False


async def test_people_are_asked_for_in_batches_of_fifty():
    seen: list = []
    found = await contacts_client.people([f"c{i}" for i in range(60)], _fake(seen))
    assert len(found) == 60 and [s[0] for s in seen] == ["GET", "GET"]


async def test_each_funded_board_is_shared_once_with_its_latest_filing(session):
    session.add_all([
        Funding(accession="0001-26-000001", cik="1", company="Acme", filed_on=date.today().replace(day=1), board="ashby:acme"),
        Funding(accession="0001-26-000002", cik="1", company="Acme", filed_on=date.today(), board="ashby:acme"),
        Funding(accession="0002-26-000001", cik="2", company="Nobody", filed_on=date.today()),
    ])  # fmt: skip
    await session.flush()
    seen: list = []
    assert await share(session, _fake(seen)) == 1
    assert seen == [("PUT", "/companies/ashby:acme", "Bearer t")]


async def test_the_funded_list_shows_the_people_the_contacts_service_found(client, session, monkeypatch):
    auth, jobs = await _setup(session)
    monkeypatch.setattr(contacts_client, "_client", lambda: _fake([]))
    found = (await client.get("/dashboard/funded", headers=auth)).json()
    assert found[0]["officers"] == [{"name": "Jane Doe", "role": "CEO"}]
    assert "board" not in found[0]


async def test_the_contacts_role_gets_its_own_database_and_no_way_into_skillfits():
    url = os.environ["DATABASE_URL"]
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        await provision(conn, PASSWORD, role=PROBE, db=PROBE)
        await provision(conn, PASSWORD, role=PROBE, db=PROBE)
    host = url.split("@", 1)[1].split("/", 1)[0]
    own = await asyncpg.connect(f"postgresql://{PROBE}:{PASSWORD}@{host}/{PROBE}")
    await own.close()
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await asyncpg.connect(f"postgresql://{PROBE}:{PASSWORD}@{host}/{url.rsplit('/', 1)[1]}")
    async with engine.connect() as conn:
        await conn.exec_driver_sql(f"DROP DATABASE {PROBE}")
        await conn.exec_driver_sql(f"DROP ROLE {PROBE}")
    await engine.dispose()


async def test_an_unsafe_password_is_refused_before_any_sql_runs():
    with pytest.raises(ValueError):
        await provision(None, "short'; DROP TABLE users;--")


async def test_the_feed_role_reads_the_two_feed_views_and_nothing_else():
    url = os.environ["DATABASE_URL"]
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        await provision(conn, PASSWORD, role=PROBE, db=PROBE)
        await share_views(conn, PROBE)
    host, main = url.split("@", 1)[1].split("/", 1)[0], url.rsplit("/", 1)[1]
    reader = await asyncpg.connect(f"postgresql://{PROBE}:{PASSWORD}@{host}/{main}")
    try:
        assert await reader.fetchval("SELECT count(*) FROM feed_open_jobs") >= 0
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            await reader.fetch("SELECT * FROM users LIMIT 1")
    finally:
        await reader.close()
    async with engine.connect() as conn:
        await conn.exec_driver_sql(
            f"REVOKE ALL ON feed_open_jobs, feed_raises, feed_agency_signals FROM {PROBE}"
        )
        await conn.exec_driver_sql(f'REVOKE ALL ON DATABASE "{main}" FROM {PROBE}')
        await conn.exec_driver_sql(f"REVOKE ALL ON SCHEMA public FROM {PROBE}")
        await conn.exec_driver_sql(f"DROP DATABASE {PROBE}")
        await conn.exec_driver_sql(f"DROP ROLE {PROBE}")
    await engine.dispose()
