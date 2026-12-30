"""Champignon: residencies, commissions and other work that is not a normal job. Writes data/odd.json.
 - NZ residencies and commissions come from patronage.nz, whose robots.txt allows this feed. Facts and link only, not their text.
 - A few standing ones are kept by hand below; each day their own page is looked at, and "applications are closed" takes them off.
A source that fails keeps its last good list; anything past its date goes."""

import calendar, datetime as dt, hashlib, json, re
import requests
from hunger.paths import DATA, today
from hunger.reading.ad_facts import text

FEED = "https://patronage.nz/api/public/opportunities?page={}"
SHUT = re.compile(r"applications? (are|is|have) (now )?closed|no longer accepting", re.I)
DOC = "https://www.doc.govt.nz/get-involved/volunteer/in-your-region/"
HAND = [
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
        url=DOC + "west-coast/welcome-flat-hut-volunteer-warden/",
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
        url=DOC + "taranaki/te-papa-kura-o-taranaki-hut-wardens/",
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
    d = dt.date.fromisoformat(day)
    m = (d.month - 1) // 3 * 3 + 3
    return dt.date(d.year, m, calendar.monthrange(d.year, m)[1]).isoformat()


def who(t):
    if re.search(r"(citizens?|permanent residents?)\b", t, re.I) or re.search(
        r"hold New Zealand residency", t, re.I
    ):
        return "residents"
    if re.search(
        r"(New Zealand|NZ|Aotearoa|Auckland)[- ]based|based in (Aotearoa|New Zealand)|Aotearoa writers|local Auckland artists",
        t,
        re.I,
    ):
        return "nzbased"
    return "ask"


def rows(items):
    out = {}
    for x in items:
        if x["country"] != "NZ" or x["type"] not in ("Residency", "Commission"):
            continue
        u = x.get("external_url") or ""
        u = u if u.startswith("https://") else x["url"]
        pay = (x.get("funding") or {}).get("range") or ""
        out[x["id"][:12]] = dict(
            title=x["title"],
            employer=re.split(r" [–—/] ", x["organiser"])[0].strip(),
            city=x["city"] or "",
            url=u,
            closes=x["deadline"] or "",
            pay=pay,
            flags=[who(f"{x['description']} {x['full_description']}")],
        )
    return out


def feed():
    items = []
    for p in range(1, 11):
        r = requests.get(
            FEED.format(p),
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily job page)"},
            timeout=25,
        )
        r.raise_for_status()
        d = r.json()
        items += d["data"]
        if not d["meta"]["has_more"]:
            break
    if not items:
        raise ValueError("feed is empty")
    return rows(items)


def standing(h, was, day):
    """still open on its own page today? None = the page says closed"""
    try:
        r = requests.get(
            h["url"],
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily link check)"},
            timeout=25,
        )
        r.raise_for_status()
        t = text(r.text)
    except requests.RequestException:
        ok = was.get("ok", "")
    else:
        if SHUT.search(t) or h["see"].lower() not in re.sub(r"\s+", " ", t).lower():
            return None
        ok = day
    return (
        dict(
            {k: v for k, v in h.items() if k not in ("see", "quarterly")},
            closes=quarter_end(day) if h.get("quarterly") else "",
            ok=ok,
        )
        if ok
        else None
    )


def main():
    f = DATA / "odd.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    day = today()
    was = old.get("rows", {})
    err = None
    out = {}
    try:
        got = {k: {**r, "ok": day} for k, r in feed().items()}
        checked = day
    except Exception as e:
        err = f"{type(e).__name__}"
        checked = old.get("checked", "")
        got = {k: r for k, r in was.items() if not k.startswith("h-")}
    for h in HAND:
        k = "h-" + hashlib.sha1(h["url"].encode()).hexdigest()[:8]
        r = standing(h, was.get(k, {}), day)
        if r:
            got[k] = r
    for k, r in got.items():
        if not r["closes"] or r["closes"] >= day:
            out[k] = {**r, "first": was.get(k, {}).get("first", day)}
    f.write_text(
        json.dumps(
            dict(checked=checked, error=err, rows=out), ensure_ascii=False, indent=1, sort_keys=True
        )
    )
    print(len(out), "odd ones", err or "")


if __name__ == "__main__":
    main()
