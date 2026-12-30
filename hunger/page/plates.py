"""First guess at what a job is: chips (pays the bills), chicken (may count towards staying), cake (work you would love).
A job can be several. The person's own tags always win, on the page."""

import re

EASY = re.compile(
    r"\bcasual\b|part.?time|\bseasonal\b|\bsummer\b|\b0\.\d+ ?FTE|\b\d+(\.\d+)? ?h(ours)?(/| (a|per) )week|\blabourer\b|\bpicker\b|\bpacker\b|farm assistant|\bcleaner\b|\bbarista\b|\bretail assistant\b|\busher\b|front of house|\bapprentice\b",
    re.I,
)
HARD = re.compile(
    r"\b(senior|lead|manager|director|head|principal|curator|tutor|lecturer|technologist|educator|scientist|registered)\b",
    re.I,
)
LOVE = re.compile(
    r"ranger|biodivers|conserv|ecolog|(?<!house)(?<!house[ -])(?<!book)(?<!book[ -])(?<!shop)(?<!store)(?<!time)keeper|animal (care|shelter|health)|penguin|whale|zoo|museum|curator|collection|exhibition|gallery|heritage|theatre|festival|drama|\bfilm\b|garden|forest|geolog|geomorph|volcan|drone|\buav\b|illustrat|\bartist\b|creative",
    re.I,
)
LOW = 25  # fewer jobs than this on one plate: time to find another source
LINE = 35.0  # INZ Skilled Migrant median wage used in content.py, dollars an hour


def hourly(pay):
    """Lowest pay in the ad as dollars an hour, or None when it cannot be read safely."""
    if not pay or "A$" in pay or "US$" in pay:
        return None
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", pay)
    if not m:
        return None
    n = float(m[1].replace(",", ""))
    if re.search(r"/ ?h|per hour|an hour", pay, re.I):
        return n
    if n < 1000 and re.search(r"\d ?k\b", pay, re.I):
        n *= 1000
    return n / 2080 if n >= 20000 else None


def guess(title, pay="", flags=(), accredited=False, picked=False):
    chips = bool(EASY.search(title) and not HARD.search(title)) or "noexp" in flags
    bound = {"us", "nationality"} & set(flags)
    h = hourly(pay)
    short = re.search(r"casual|part.?time|FTE|/week|contractor|seasonal", f"{title} {pay}", re.I)
    chicken = not bound and not short and (h >= LINE if h else accredited or "visa" in flags)
    if re.search(r"\(volunteer|artist.in.residence|\bresidency\b", title, re.I):
        return ["champignon"]
    return [
        k
        for k, v in (
            ("chips", chips),
            ("chicken", chicken),
            ("cake", picked or bool(LOVE.search(title))),
        )
        if v
    ]
