import csv
import io
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.customers import add, revoke
from app.feed.build_feed import build
from app.feed.csv_feed import COLUMNS, money
from app.feed.niches_feed import in_niche

TODAY = datetime.now(UTC)
JOB = text("""INSERT INTO feed_open_jobs (board, company, title, url, location, salary_min, salary_max,
  salary_currency, first_seen_at) VALUES (:board, :company, :title, :url, 'Remote', :low, :high, 'USD', :seen)""")
RAISE = text(
    "INSERT INTO feed_raises VALUES (:board, :legal, :raised, :filed, '1999999', '0001999999-26-000001')"
)


async def _seed(source):
    jobs = [
        ("ashby:acme", "Acme", "Senior Security Engineer", 170_000, 210_000, 2),
        ("ashby:acme", "Acme", "Detection Engineer", 160_000, 190_000, 20),
        ("ashby:acme", "Acme", "Account Executive", None, None, 1),
        ("zeta", "Zeta", "Product Security Lead", None, None, 30),
        ("oldco", "Oldco", "AppSec Engineer", None, None, 1),
    ]
    for board, company, title, low, high, days in jobs:
        seen = TODAY - timedelta(days=days)
        await source.execute(
            JOB,
            dict(
                board=board,
                company=company,
                title=title,
                url=f"https://jobs/{title}",
                low=low,
                high=high,
                seen=seen,
            ),
        )
    for board, legal, raised, days in (
        ("ashby:acme", "Acme Robotics, Inc.", 8_200_000, 20),
        ("zeta", "Zeta", 900_000, 5),
        ("oldco", "Oldco", 5_000_000, 400),
    ):
        await source.execute(
            RAISE, dict(board=board, legal=legal, raised=raised, filed=(TODAY - timedelta(days=days)).date())
        )
    await source.flush()


def test_security_titles_are_in_and_clearance_or_guard_jobs_are_out():
    assert all(
        in_niche("security", t)
        for t in ("AppSec Engineer", "Detection Engineer", "SOC Analyst", "Cybersecurity Lead")
    )
    assert not any(
        in_niche("security", t)
        for t in ("Account Executive", "Backend Engineer (Secret Clearance)", "Security Guard", None)
    )


async def test_companies_that_raised_recently_and_hire_in_the_niche_come_first_by_new_roles(source):
    await _seed(source)
    found = await build(source, "security", fresh_days=180, new_days=7)
    assert [c["company"] for c in found] == ["Acme", "Zeta"]
    acme = found[0]
    assert (acme["open_roles"], acme["new_roles"], acme["pay"]) == (2, 1, (160_000, 210_000))
    assert acme["filing_url"].endswith("/1999999/000199999926000001/")


async def test_a_paying_customer_gets_the_csv_and_others_do_not(client, session, source):
    await _seed(source)
    _, key = await add(session, "Shield Talent", "security")
    r = await client.get(f"/feeds/security.csv?key={key}")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.text)))
    assert tuple(rows[0]) == COLUMNS
    assert (
        rows[1][0] == "Acme"
        and rows[1][1] == "$8.2M"
        and rows[1][-1] == "Raised $8.2M 20 days ago; 1 new security role this week"
    )
    assert (await client.get(f"/feeds/security.csv?key={'x' * 40}")).status_code == 401
    assert (await client.get(f"/feeds/fintech.csv?key={key}")).status_code == 404


async def test_a_revoked_key_stops_working(client, session, source):
    customer_id, key = await add(session, "Shield Talent", "security")
    assert await revoke(session, customer_id)
    assert (await client.get(f"/feeds/security.csv?key={key}")).status_code == 401


def test_raises_read_like_people_say_them():
    assert [money(8_200_000), money(3_000_000), money(750_000), money(None)] == ["$8.2M", "$3M", "$750K", ""]


async def test_officers_from_the_contacts_service_land_in_the_feed(client, session, source, monkeypatch):
    await _seed(source)
    _, key = await add(session, "Shield Talent", "security")

    async def people(boards):
        return {"ashby:acme": [{"name": "Jane Doe", "role": "CEO"}]}

    monkeypatch.setattr("app.api.feed_routes.officers", people)
    rows = list(csv.reader(io.StringIO((await client.get(f"/feeds/security.csv?key={key}")).text)))
    assert rows[1][COLUMNS.index("officers")] == "Jane Doe (CEO)"
