import logging

import httpx

from app.core.config_core import get_settings

log = logging.getLogger(__name__)
BATCH = 50


def _client() -> httpx.AsyncClient | None:
    s = get_settings()
    if not (s.CONTACTS_URL and s.CONTACTS_TOKEN):
        return None
    return httpx.AsyncClient(
        base_url=s.CONTACTS_URL, headers={"Authorization": f"Bearer {s.CONTACTS_TOKEN}"}, timeout=5.0
    )


async def _batched(client: httpx.AsyncClient, path: str, param: str, keys: list[str]) -> dict:
    found: dict = {}
    for i in range(0, len(keys), BATCH):
        try:
            r = await client.get(path, params={param: ",".join(keys[i : i + BATCH])})
            r.raise_for_status()
            found |= r.json()
        except (httpx.HTTPError, ValueError) as e:
            log.warning("contacts %s failed: %s", path, repr(e)[:120])
    return found


async def officers(boards: list[str], client: httpx.AsyncClient | None = None) -> dict[str, list[dict]]:
    client = client or _client()
    return await _batched(client, "/people", "companies", boards) if client and boards else {}


async def companies(keys: list[str], client: httpx.AsyncClient | None = None) -> dict[str, dict]:
    client = client or _client()
    return await _batched(client, "/companies", "keys", keys) if client and keys else {}


async def track(key: str, name: str, website: str, client: httpx.AsyncClient | None = None) -> bool:
    client = client or _client()
    if client is None:
        return False
    try:
        r = await client.put(f"/companies/{key}", json={"name": name[:200], "website": website})
        return r.status_code == 204
    except httpx.HTTPError as e:
        log.warning("contacts: tracking %s failed: %s", key, repr(e)[:120])
        return False
