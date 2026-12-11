import re

from app.services.requirements_services import EXPERIENCE_WORDS, years_required

SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
ABOUT_US = re.compile(
    r"(?<!\w)(?:we|we've|our|us|company|clients|customers|founded|history|serving)(?!\w)", re.I
)
MAX_YEARS, KEEP = 15, 2


def years_sentences(text: str | None) -> list[str]:
    found = []
    for sentence in SENTENCE.split(text or ""):
        sentence = " ".join(sentence.split())
        if not EXPERIENCE_WORDS.search(sentence) or ABOUT_US.search(sentence) or len(sentence) > 300:
            continue
        years = years_required([sentence])
        if years is not None and years <= MAX_YEARS:
            found.append(sentence)
        if len(found) == KEEP:
            break
    return found
