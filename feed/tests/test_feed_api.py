import csv
import io

from app.customers import add, revoke
from app.feed.csv_feed import COLUMNS, money
from tests.test_feed import _seed


async def test_a_paying_customer_gets_the_csv_and_others_do_not(client, session, source):
    await _seed(source)
    _, key = await add(session, "Shield Talent", "security")
    r = await client.get(f"/feeds/security.csv?key={key}")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.text)))
    assert tuple(rows[0]) == COLUMNS
    acme, quiet = rows[1], rows[2]
    col = {name: i for i, name in enumerate(COLUMNS)}
    assert acme[col["raised (if filed)"]] == "$8.2M"
    assert acme[col["why it's a lead"]] == "Raised $8.2M 20 days ago; 1 new security role this week"
    assert (acme[col["likely contact"]], quiet[col["raised (if filed)"]]) == ("Founder or CTO", "")
    assert quiet[col["why it's a lead"]] == "1 new security role this week"
    assert "site%3Alinkedin.com/in" in acme[col["find on LinkedIn"]]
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
    assert rows[1][COLUMNS.index("officers (from filing)")] == "Jane Doe (CEO)"
    assert rows[1][COLUMNS.index("likely contact")] == ""
