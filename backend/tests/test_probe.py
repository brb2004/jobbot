import httpx

from app.ingest.pace_ingest import Pace
from app.ingest.probe_ingest import classify, probe
from app.ingest.run_probe import compare

JSON = {"content-type": "application/json"}
HTML = {"content-type": "text/html"}


def test_each_answer_maps_to_a_verdict_and_the_check_that_fired():
    assert classify(200, httpx.Headers(JSON), "{}") == ("ok", "200 json")
    assert classify(404, httpx.Headers(JSON), "{}") == ("gone", "404")
    assert classify(429, httpx.Headers(JSON), "") == ("rate limited", "429")
    cf = httpx.Headers({**HTML, "server": "cloudflare", "cf-mitigated": "challenge"})
    assert classify(403, cf, "<title>Just a moment...</title>") == ("refused", "cloudflare challenge page")
    assert classify(403, httpx.Headers({"server": "AkamaiGHost"}), "") == ("refused", "akamai 403")
    assert classify(502, httpx.Headers(JSON), "") == ("error", "502")


async def test_probing_a_board_records_its_host_and_why_it_failed():
    def answer(r: httpx.Request) -> httpx.Response:
        if "deleted" in r.url.path:
            return httpx.Response(404, json={"error": "not found"})
        if "walled" in r.url.path:
            return httpx.Response(403, headers={"server": "cloudflare"}, text="Access denied")
        if "slow" in r.url.path:
            raise httpx.ConnectTimeout("timed out")
        return httpx.Response(200, json={"jobs": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as c:
        pace = Pace(gap=0)
        gone = await probe(c, pace, "greenhouse", "deleted", "deleted")
        walled = await probe(c, pace, "ashby", "walled", "ashby:walled")
        slow = await probe(c, pace, "lever", "slow", "lever:slow")
        fine = await probe(c, pace, "greenhouse", "stripe", "stripe")
    assert (gone.verdict, gone.host) == ("gone", "boards-api.greenhouse.io")
    assert (walled.verdict, walled.check, walled.host) == ("refused", "cloudflare 403", "api.ashbyhq.com")
    assert (slow.verdict, slow.check) == ("refused", "timeout")
    assert fine.verdict == "ok"


def test_a_board_that_answers_home_but_refuses_the_server_is_flagged():
    def row(board, verdict, check="", host="boards-api.greenhouse.io", address="1.2.3.4"):
        return {"board": board, "verdict": verdict, "check": check, "host": host, "exit_address": address}

    home = {"a": row("a", "ok"), "b": row("b", "gone"), "c": row("c", "ok")}
    server = {
        "a": row("a", "refused", "cloudflare 403", address="20.1.2.3"),
        "b": row("b", "gone"),
        "c": row("c", "ok"),
    }
    found = compare(home, server)
    assert (
        found[0].startswith("refuses servers  a") and "cloudflare 403" in found[0] and "20.1.2.3" in found[0]
    )
    assert found[1] == "gone             b" and len(found) == 2
