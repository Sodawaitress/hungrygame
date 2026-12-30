"""Champignon: residencies, commissions and other work that is not a normal job. Writes data/odd.json.
 - NZ residencies and commissions come from patronage.nz, whose robots.txt allows this feed. Facts and link only, not their text.
 - A few standing ones are kept by hand below; each day their own page is looked at, and "applications are closed" takes them off.
A source that fails keeps its last good list; anything past its date goes."""

import calendar
import datetime as dt
import hashlib
import json
import re

import requests

from hunger.paths import DATA, today
from hunger.reading.ad_facts import plain_text

FEED = "https://patronage.nz/api/public/opportunities?page={}"
SAYS_CLOSED = re.compile(r"applications? (are|is|have) (now )?closed|no longer accepting", re.I)
DOC_SITE = "https://www.doc.govt.nz/get-involved/volunteer/in-your-region/"
KEPT_BY_HAND = [
    dict(
        title="Artist residency, 2 to 6 weeks",
        employer="Driving Creek",
        city="Coromandel",
        url="https://drivingcreek.nz/pottery-and-residency/",
        see="residenc",
        quarterly=True,
        pay="",
        flags=["ask"],
        do=[
            "Work on your own project in a potters' village, any art form and any level",
            "Help out 8 to 10 hours a week",
            "Leave one work for the programme",
        ],
        need=[
            "No fee, and basic accommodation is free",
            "Artists are chosen four times a year",
            "Residents in 2026 included artists from Argentina and Australia",
        ],
    ),
    dict(
        title="Artist residency, one month in a hill cottage",
        employer="Stoddart Cottage Trust",
        city="Purau, Banks Peninsula",
        url="https://www.stoddartcottage.nz/artist-residency",
        see="2027 Residency are now open",
        pay="",
        flags=["ask"],
        do=["Make your own work in a cottage with a small studio above Purau Bay"],
        need=[
            "You live outside the Diamond Harbour and Southern Banks Peninsula area",
            "Your own transport",
            "The cottage is free; you share the cost of power and water",
        ],
    ),
    dict(
        title="Hut warden at the hot springs, two weeks to a month",
        employer="Department of Conservation",
        city="Welcome Flat, West Coast",
        url=DOC_SITE + "west-coast/welcome-flat-hut-volunteer-warden/",
        see="Volunteers must be able",
        pay="",
        flags=["unpaid", "ask"],
        do=[
            "Greet trampers and check bookings",
            "Pass on the daily weather forecast",
            "Clean the hut, with some light track work, about 4 hours a day",
        ],
        need=[
            "At least 20 years old",
            "First aid training",
            "Fit enough to carry a heavy pack for 6 hours",
            "New Zealand outdoor experience",
            "A police record check",
        ],
    ),
    dict(
        title="Hut warden on the mountain, holidays and summer weekends",
        employer="Department of Conservation",
        city="Taranaki",
        url=DOC_SITE + "taranaki/te-papa-kura-o-taranaki-hut-wardens/",
        see="hut wardens are required",
        pay="",
        flags=["unpaid", "ask"],
        do=["Help visitors and check hut tickets", "Keep the hut and toilets clean"],
        need=[
            "Experienced tramper with a high level of fitness",
            "Fluent English",
            "A police record check",
        ],
    ),
]


def quarter_end(day):
    date = dt.date.fromisoformat(day)
    last_month = (date.month - 1) // 3 * 3 + 3
    return dt.date(date.year, last_month, calendar.monthrange(date.year, last_month)[1]).isoformat()


def who_may_apply(words):
    if re.search(r"(citizens?|permanent residents?)\b", words, re.I) or re.search(
        r"hold New Zealand residency", words, re.I
    ):
        return "residents"
    if re.search(
        r"(New Zealand|NZ|Aotearoa|Auckland)[- ]based|based in (Aotearoa|New Zealand)|Aotearoa writers|local Auckland artists",
        words,
        re.I,
    ):
        return "nzbased"
    return "ask"


def rows_from(items):
    found = {}
    for item in items:
        if item["country"] != "NZ" or item["type"] not in ("Residency", "Commission"):
            continue
        url = item.get("external_url") or ""
        url = url if url.startswith("https://") else item["url"]
        pay = (item.get("funding") or {}).get("range") or ""
        found[item["id"][:12]] = dict(
            title=item["title"],
            employer=re.split(r" [–—/] ", item["organiser"])[0].strip(),
            city=item["city"] or "",
            url=url,
            closes=item["deadline"] or "",
            pay=pay,
            flags=[who_may_apply(f"{item['description']} {item['full_description']}")],
        )
    return found


def read_feed():
    items = []
    for page in range(1, 11):
        reply = requests.get(
            FEED.format(page),
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily job page)"},
            timeout=25,
        )
        reply.raise_for_status()
        answer = reply.json()
        items += answer["data"]
        if not answer["meta"]["has_more"]:
            break
    if not items:
        raise ValueError("feed is empty")
    return rows_from(items)


def check_standing(job, before, day):
    """still open on its own page today? None = the page says closed"""
    try:
        reply = requests.get(
            job["url"],
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily link check)"},
            timeout=25,
        )
        reply.raise_for_status()
        page_text = plain_text(reply.text)
    except requests.RequestException:
        last_seen_open = before.get("ok", "")
    else:
        if (
            SAYS_CLOSED.search(page_text)
            or job["see"].lower() not in re.sub(r"\s+", " ", page_text).lower()
        ):
            return None
        last_seen_open = day
    return (
        dict(
            {key: value for key, value in job.items() if key not in ("see", "quarterly")},
            closes=quarter_end(day) if job.get("quarterly") else "",
            ok=last_seen_open,
        )
        if last_seen_open
        else None
    )


def main():
    file = DATA / "odd.json"
    before = json.loads(file.read_text()) if file.exists() else {}
    day = today()
    rows_before = before.get("rows", {})
    problem = None
    rows = {}
    try:
        found = {key: {**job, "ok": day} for key, job in read_feed().items()}
        checked = day
    except Exception as error:
        problem = f"{type(error).__name__}"
        checked = before.get("checked", "")
        found = {key: job for key, job in rows_before.items() if not key.startswith("h-")}
    for kept_job in KEPT_BY_HAND:
        key = "h-" + hashlib.sha1(kept_job["url"].encode()).hexdigest()[:8]
        job = check_standing(kept_job, rows_before.get(key, {}), day)
        if job:
            found[key] = job
    for key, job in found.items():
        if not job["closes"] or job["closes"] >= day:
            rows[key] = {**job, "first": rows_before.get(key, {}).get("first", day)}
    file.write_text(
        json.dumps(
            dict(checked=checked, error=problem, rows=rows),
            ensure_ascii=False,
            indent=1,
            sort_keys=True,
        )
    )
    print(len(rows), "odd ones", problem or "")


if __name__ == "__main__":
    main()
