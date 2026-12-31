"""When does an ad close? Only days the page ties to applying: an office that is closed for Christmas does not count."""

import datetime as dt
import re

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
CLOSING_WORDS = r"(?:applications?(?: for this (?:role|position|vacancy))?(?: will)? closes?|closing date|closes on|apply by|(?:vacancy|role|position|job) closes)"
# "at 5pm on Sunday the" may stand between the words and the day; another sentence may not
BETWEEN = r"[^.!?]{0,30}?(?:\d{1,2}[.:]\d\d ?[ap]m[^.!?]{0,20}?)?"
DAYS = [
    (rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)?[ -]{MONTH},?[ -](20\d\d)\b", "dmy"),
    (rf"\b{MONTH} (\d{{1,2}})(?:st|nd|rd|th)?,? (20\d\d)\b", "mdy"),
    (r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", "dmy"),
]


def as_day(parts, order):
    if order == "mdy":
        parts = (parts[1], parts[0], parts[2])
    day, month, year = parts
    month = int(month) if month.isdigit() else MONTHS.index(month.lower()) + 1
    try:
        return dt.date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def closing_days(text):
    """every day the page gives for closing, in order; a day without its year is left out"""
    text = re.sub(r"[\s\u200b*]+", " ", text)
    found = {
        as_day(match.groups(), order)
        for pattern, order in DAYS
        for match in re.finditer(CLOSING_WORDS + BETWEEN + pattern, text, re.I)
    }
    return sorted(found - {None})


def closes_on(days, today):
    """A page can carry an old day beside the new one. The next one still to come counts; when all have passed, the last."""
    coming = [day for day in days if day >= today]
    return min(coming) if coming else max(days, default="")
