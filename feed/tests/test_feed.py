from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.feed.build_feed import build
from app.feed.csv_feed import COLUMNS
from app.feed.niches_feed import in_niche
from app.leads import sheet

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
        ("zeta", "Zeta", "Product Security Lead", None, None, 25),
        ("quietco", "Quietco", "AppSec Engineer", None, None, 3),
        ("staleco", "Staleco", "SOC Analyst", None, None, 45),
        *[("bigco", "Bigco", f"Security Engineer {i}", None, None, 1) for i in range(151)],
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
        ("quietco", "Quietco", 5_000_000, 400),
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


def test_selling_installing_or_guarding_security_is_not_a_security_role():
    assert not any(
        in_niche("security", t)
        for t in ("Residential Security Sales Representative", "Commercial Security Service Technician",
                  "Physical Security Manager, APAC", "Director of Marketing - Storage Security",
                  "Underwriter, Cyber", "Cybersecurity Recruiter")
    )  # fmt: skip
    assert in_niche("security", "Information System Security Officer (ISSO)")


async def test_startups_hiring_in_the_niche_this_month_are_listed_with_any_recent_raise(source):
    await _seed(source)
    found = await build(source, "security", fresh_days=180, new_days=7)
    assert [c["company"] for c in found] == ["Acme", "Quietco", "Zeta"]
    acme, quiet, zeta = found
    assert (acme["open_roles"], acme["new_roles"], acme["pay"]) == (2, 1, (160_000, 210_000))
    assert acme["filing_url"].endswith("/1999999/000199999926000001/")
    assert (acme["careers"], zeta["careers"]) == (
        "https://jobs.ashbyhq.com/acme",
        "https://job-boards.greenhouse.io/zeta",
    )
    assert (quiet["raised"], quiet["filing_url"]) == (None, None)


async def test_the_lead_sheet_can_be_printed_without_the_web_server(source):
    assert (await sheet(source, "security")).splitlines()[0].split(",")[0] == COLUMNS[0]
