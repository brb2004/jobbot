import argparse
import asyncio
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

from app.ingest.boards_ingest import BOARDS_FILE, HEADERS, by_source, load_slugs
from app.ingest.probe_ingest import probe_all

FIELDS = ("board", "host", "verdict", "check", "status", "exit_address", "checked_at")
IP_ECHO = "https://api.ipify.org"


async def exit_address(client: httpx.AsyncClient) -> str:
    try:
        return (await client.get(IP_ECHO)).text.strip()
    except httpx.HTTPError:
        return "unknown"


def boards() -> list[tuple[str, str, str]]:
    groups = by_source(load_slugs(BOARDS_FILE.read_text()))
    return [(src.name, slug, src.key(slug)) for src, slugs in groups.items() for slug in slugs]


async def run(out: Path) -> str:
    async with httpx.AsyncClient(timeout=20, headers=HEADERS) as client:
        address = await exit_address(client)
        answers = await probe_all(client, boards())
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows((a.board, a.host, a.verdict, a.check, a.status or "", address, now) for a in answers)
    counts = {}
    for a in answers:
        counts[a.verdict] = counts.get(a.verdict, 0) + 1
        if a.verdict != "ok":
            print(f"{a.verdict:13} {a.board:40} {a.host:28} {a.check}")
    return f"from {address}: " + "  ".join(f"{k}: {n}" for k, n in sorted(counts.items()))


def read(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8") as f:
        return {row["board"]: row for row in csv.DictReader(f)}


def compare(home: dict[str, dict], server: dict[str, dict]) -> list[str]:
    lines = []
    for board, s in sorted(server.items()):
        h = home.get(board)
        if h and h["verdict"] == "ok" and s["verdict"] in ("refused", "rate limited"):
            lines.append(
                f"refuses servers  {board:32} {s['host']:28} {s['check']} (from {s['exit_address']})"
            )
        elif s["verdict"] == "gone" and (h is None or h["verdict"] == "gone"):
            lines.append(f"gone             {board}")
    return lines


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m app.ingest.run_probe")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("probe").add_argument("out", type=Path)
    both = sub.add_parser("compare")
    both.add_argument("home", type=Path)
    both.add_argument("server", type=Path)
    args = p.parse_args()
    if args.command == "probe":
        print(asyncio.run(run(args.out)))
    else:
        found = compare(read(args.home), read(args.server))
        print(
            "\n".join(found) or "no differences: nothing refuses the server that answers home",
            file=sys.stdout,
        )
