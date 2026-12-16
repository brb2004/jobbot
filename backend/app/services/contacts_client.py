import logging

import httpx

from app.core.config_core import get_settings

log = logging.getLogger(__name__)
TIMEOUT = 3.0
BATCH = 50


def _client() -> httpx.AsyncClient | None:
    s = get_settings()
    if not (s.CONTACTS_URL and s.CONTACTS_TOKEN):
        return None
    headers = {"Authorization": f"Bearer {s.CONTACTS_TOKEN}"}
    return httpx.AsyncClient(base_url=s.CONTACTS_URL, headers=headers, timeout=TIMEOUT)


async def track(key: str, company: dict, client: httpx.AsyncClient | None = None) -> bool:
    client = client or _client()
    if client is None:
        return False
    try:
        r = await client.put(f"/companies/{key}", json=company)
        return r.status_code == 204
    except httpx.HTTPError as e:
        log.warning("contacts: tracking %s failed: %s", key, repr(e)[:120])
        return False


async def people(keys: list[str], client: httpx.AsyncClient | None = None) -> dict[str, list[dict]]:
    client = client or _client()
    if client is None or not keys:
        return {}
    found: dict[str, list[dict]] = {}
    for i in range(0, len(keys), BATCH):
        try:
            r = await client.get("/people", params={"companies": ",".join(keys[i : i + BATCH])})
            r.raise_for_status()
            found |= r.json()
        except (httpx.HTTPError, ValueError) as e:
            log.warning("contacts: people lookup failed: %s", repr(e)[:120])
    return found
