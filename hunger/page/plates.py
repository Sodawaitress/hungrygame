"""First guess at what a job is: chips (pays the bills), chicken (may count towards staying), cake (work you would love).
A job can be several. The person's own tags always win, on the page."""

import re

PAYS_THE_BILLS = re.compile(
    r"\bcasual\b|part.?time|\bseasonal\b|\bsummer\b|\b0\.\d+ ?FTE|\b\d+(\.\d+)? ?h(ours)?(/| (a|per) )week|\blabourer\b|\bpicker\b|\bpacker\b|farm assistant|\bcleaner\b|\bbarista\b|\bretail assistant\b|\busher\b|front of house|\bapprentice\b",
    re.I,
)
SKILLED_TITLE = re.compile(
    r"\b(senior|lead|manager|director|head|principal|curator|tutor|lecturer|technologist|educator|scientist|registered)\b",
    re.I,
)
LOVED_WORK = re.compile(
    r"ranger|biodivers|conserv|ecolog|(?<!house)(?<!house[ -])(?<!book)(?<!book[ -])(?<!shop)(?<!store)(?<!time)keeper|animal (care|shelter|health)|penguin|whale|zoo|museum|curator|collection|exhibition|gallery|heritage|theatre|festival|drama|\bfilm\b|garden|forest|geolog|geomorph|volcan|drone|\buav\b|illustrat|\bartist\b|creative",
    re.I,
)
RUNNING_LOW = 25  # fewer jobs than this on one plate: time to find another source
SKILLED_WAGE = 35.0  # INZ Skilled Migrant median wage used in content.py, dollars an hour


def lowest_hourly(pay):
    """Lowest pay in the ad as dollars an hour, or None when it cannot be read safely."""
    if not pay or "A$" in pay or "US$" in pay:
        return None
    found = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", pay)
    if not found:
        return None
    amount = float(found[1].replace(",", ""))
    if re.search(r"/ ?h|per hour|an hour", pay, re.I):
        return amount
    if amount < 1000 and re.search(r"\d ?k\b", pay, re.I):
        amount *= 1000
    return amount / 2080 if amount >= 20000 else None


def guess_plates(title, pay="", flags=(), accredited=False, picked=False):
    chips = (
        bool(PAYS_THE_BILLS.search(title) and not SKILLED_TITLE.search(title)) or "noexp" in flags
    )
    bound = {"us", "nationality"} & set(flags)
    by_hour = lowest_hourly(pay)
    short = re.search(r"casual|part.?time|FTE|/week|contractor|seasonal", f"{title} {pay}", re.I)
    chicken = (
        not bound
        and not short
        and (by_hour >= SKILLED_WAGE if by_hour else accredited or "visa" in flags)
    )
    if re.search(r"\(volunteer|artist.in.residence|\bresidency\b", title, re.I):
        return ["champignon"]
    return [
        plate
        for plate, fits in (
            ("chips", chips),
            ("chicken", chicken),
            ("cake", picked or bool(LOVED_WORK.search(title))),
        )
        if fits
    ]
