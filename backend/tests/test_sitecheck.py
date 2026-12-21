from app.ingest.sitecheck_ingest import Visit, verdict


def visit(**kw):
    base = {"site": "example.com", "url": "https://example.com/", "status": 200, "title": "Home", "html": ""}
    return Visit(**{**base, **kw})


def test_a_page_that_loads_normally_is_not_a_block():
    assert verdict(visit())[0] == "loads"


def test_a_bot_check_still_showing_names_whose_check_it_is():
    assert verdict(visit(status=403, title="Just a moment..."))[1].startswith("cloudflare")
    assert verdict(visit(title="Pardon Our Interruption"))[1].startswith("imperva")
    assert verdict(visit(status=403, html='<iframe src="https://geo.captcha-delivery.com/c">'))[1].startswith(
        "datadome"
    )
    assert verdict(visit(status=403, title="", server="AkamaiGHost"))[1].startswith("plain 403")


def test_a_page_that_never_answers_counts_as_refused():
    assert verdict(visit(status=None, title="", error="TimeoutError")) == ("refused", "TimeoutError")


def test_a_real_page_that_embeds_a_captcha_widget_or_asks_to_sign_in_is_not_a_block():
    turnstile = '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script>'
    assert verdict(visit(title="Log In | Wellfound", html=turnstile))[0] == "loads"
    assert verdict(visit(status=401, title="Please sign in to continue", server="cloudflare"))[0] == "loads"


def test_the_user_agent_names_the_browser_actually_running_without_saying_headless():
    from app.ingest.sitecheck_ingest import normal_ua

    ua = normal_ua("140.0.7339.16")
    assert "Chrome/140.0.7339.16" in ua and "Headless" not in ua and "Linux" in ua
