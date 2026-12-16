from app.db.models_db import Person
from tests.conftest import AUTH

ACME = {
    "name": "Acme Robotics, Inc.",
    "cik": "1999999",
    "accession": "0001999999-26-000001",
}


async def test_every_call_but_health_needs_the_service_token(client):
    assert (await client.get("/health")).status_code == 200
    assert (await client.get("/people?companies=x")).status_code == 401
    assert (
        await client.get("/people?companies=x", headers={"Authorization": "Bearer wrong"})
    ).status_code == 401
    assert (await client.put("/companies/x", json=ACME)).status_code == 401


async def test_tracking_a_company_twice_updates_it(client):
    assert (await client.put("/companies/ashby:acme", json=ACME, headers=AUTH)).status_code == 204
    newer = ACME | {"accession": "0001999999-26-000009"}
    assert (await client.put("/companies/ashby:acme", json=newer, headers=AUTH)).status_code == 204


async def test_people_come_back_grouped_by_company_with_their_source(client, session):
    await client.put("/companies/ashby:acme", json=ACME, headers=AUTH)
    session.add(
        Person(
            company_key="ashby:acme",
            name="Jane Doe",
            role="CEO",
            source="sec_form_d",
            source_url="https://sec/x/",
        )
    )
    await session.flush()
    r = await client.get("/people?companies=ashby:acme,unknown", headers=AUTH)
    assert r.json() == {
        "ashby:acme": [
            {
                "name": "Jane Doe",
                "role": "CEO",
                "source": "sec_form_d",
                "source_url": "https://sec/x/",
                "profile_url": None,
            }
        ],
        "unknown": [],
    }


async def test_forgetting_a_company_deletes_its_people(client, session):
    await client.put("/companies/ashby:acme", json=ACME, headers=AUTH)
    session.add(
        Person(
            company_key="ashby:acme",
            name="Jane Doe",
            source="sec_form_d",
            source_url="https://sec/x/",
        )
    )
    await session.flush()
    assert (await client.delete("/companies/ashby:acme", headers=AUTH)).status_code == 204
    assert (await client.get("/people?companies=ashby:acme", headers=AUTH)).json() == {"ashby:acme": []}


async def test_bad_filing_numbers_are_rejected(client):
    r = await client.put("/companies/x", json=ACME | {"cik": "../etc"}, headers=AUTH)
    assert r.status_code == 422


async def test_companies_come_back_with_emails_focus_and_people(client, session):
    await client.put(
        "/companies/agency:shield",
        json={"name": "Shield Talent", "website": "shieldtalent.com"},
        headers=AUTH,
    )
    session.add(Person(company_key="agency:shield", name="Dana Whitfield", role="Founder", source="website",
                       source_url="https://shieldtalent.com/team", profile_url="https://www.linkedin.com/in/dana/"))  # fmt: skip
    await session.flush()
    found = (await client.get("/companies?keys=agency:shield,missing", headers=AUTH)).json()
    assert list(found) == ["agency:shield"]
    assert found["agency:shield"]["people"][0]["profile_url"] == "https://www.linkedin.com/in/dana/"
    assert (found["agency:shield"]["emails"], found["agency:shield"]["topics"]) == ([], {})
