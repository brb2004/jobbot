from types import SimpleNamespace

from app.services.extraction_services import requirements
from app.services.requirements_services import years_required
from app.services.years_text_services import years_sentences

ENSONO = (
    "Platform Engineer, Agentic AI. You will build AI agents for enterprise clients.\n"
    "What you bring: 5–8 years of experience in software engineering, AI/ML engineering, platform engineering "
    "or a related technical discipline. Strong Python."
)


def test_years_written_in_a_paragraph_are_found():
    found = years_sentences(ENSONO)
    assert len(found) == 1 and years_required(found) == 5


def test_company_bragging_is_not_a_requirement():
    assert years_sentences("We have over 30 years of experience serving clients.") == []
    assert years_sentences("Our team brings 20 years of experience in fintech.") == []
    assert years_sentences("The company was founded 10 years ago. Join us!") == []


def test_bullets_win_when_they_already_state_years():
    html = "<h3>Requirements</h3><ul><li>2+ years of Python experience</li></ul>"
    job = SimpleNamespace(content_html=html, description=ENSONO)
    assert years_required(requirements(job)) == 2


def test_the_paragraph_fills_in_when_bullets_are_silent():
    html = "<h3>Requirements</h3><ul><li>Strong Python</li></ul>"
    job = SimpleNamespace(content_html=html, description=ENSONO)
    assert years_required(requirements(job)) == 5
