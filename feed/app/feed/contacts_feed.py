import logging

import httpx

from app.core.config_core import get_settings

log = logging.getLogger(__name__)
BATCH = 50


async def officers(boards: list[str], client: httpx.AsyncClient | None = None) -> dict[str, list[dict]]:
    s = get_settings()
    if not boards or not (client or (s.CONTACTS_URL and s.CONTACTS_TOKEN)):
        return {}
    client = client or httpx.AsyncClient(
        base_url=s.CONTACTS_URL, headers={"Authorization": f"Bearer {s.CONTACTS_TOKEN}"}, timeout=3.0
    )
    found: dict[str, list[dict]] = {}
    for i in range(0, len(boards), BATCH):
        try:
            r = await client.get("/people", params={"companies": ",".join(boards[i : i + BATCH])})
            r.raise_for_status()
            found |= r.json()
        except (httpx.HTTPError, ValueError) as e:
            log.warning("contacts lookup failed: %s", repr(e)[:120])
    return found
