"""Once a day: read each company's own public job feed, work out what opened and what closed, keep data/openings.json.

Rules that keep it honest without anyone watching:
 - a feed that fails keeps its last good list and is marked, it never becomes "no jobs";
 - a list that suddenly collapses is held for one run; if the next day agrees, it is believed;
 - a job missing from a good list is closed the same day and remembered for 120 days, for people tracking it.
Only extracted facts are stored, not the ad text."""

import datetime as dt, json, os, pathlib, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
import requests
from extract import NZ, text, facts, rights

ROOT = pathlib.Path(__file__).parent
DATA = pathlib.Path(os.environ.get("XD_DATA", ROOT / "data"))
ADS = pathlib.Path(
    os.environ.get("XD_ADS", ROOT / ".cache/ads.json")
)  # full text for the writer; never committed
URL = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}

TEXT = {}


def today():
    return (
        os.environ.get("XD_TODAY")
        or dt.datetime.now(ZoneInfo("Pacific/Auckland")).date().isoformat()
    )


def download(name, kind):
    for i in range(3):
        try:
            r = requests.get(URL[kind].format(name), timeout=25)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            err = e
            if getattr(getattr(e, "response", None), "status_code", 0) in (401, 403, 404):
                break  # told no: do not push
            time.sleep(2 * (i + 1))
    raise err


def parse(kind, j):
    raw = j if isinstance(j, list) else j["jobs"]
    if not isinstance(raw, list):
        raise ValueError("feed changed shape")
    rows = {}
    for x in raw:
        if kind == "ashby":
            if x.get("isListed") is False:
                continue
            places = [x.get("location") or ""] + [
                s.get("location") or "" for s in x.get("secondaryLocations") or []
            ]
            row = (
                x["id"],
                x["title"],
                x["jobUrl"],
                x.get("publishedAt"),
                x.get("descriptionHtml"),
                (x.get("compensation") or {}).get("compensationTierSummary"),
                x.get("applicationDeadline"),
                x.get("department") or x.get("team"),
            )
        elif kind == "greenhouse":
            places = [x["location"]["name"] or ""]
            row = (
                x["id"],
                x["title"],
                x["absolute_url"],
                x.get("first_published") or x.get("updated_at"),
                x.get("content"),
                None,
                x.get("application_deadline"),
                ((x.get("departments") or [{}])[0] or {}).get("name"),
            )
        else:
            c = x["categories"]
            places = c.get("allLocations") or [c.get("location") or ""]
            body = (
                x.get("description", "")
                + "".join(f"<h3>{l['text']}</h3>{l['content']}" for l in x.get("lists", []))
                + x.get("additional", "")
            )
            row = (
                x["id"],
                x["text"],
                x["hostedUrl"],
                dt.datetime.fromtimestamp(x["createdAt"] / 1000, dt.timezone.utc).isoformat(),
                body,
                None,
                None,
                c.get("department") or c.get("team"),
            )
        places = [p for p in places if NZ.search(p)]
        if not places:
            continue
        if not row[2].startswith("https://"):
            raise ValueError("ad link is not https")
        rows[str(row[0])] = dict(
            title=row[1].strip(),
            url=row[2],
            places=places,
            posted=(row[3] or "")[:10],
            pay=row[5],
            deadline=(row[6] or "")[:10],
            **facts(row[1], text(row[4])),
        )
        if row[7]:
            rows[str(row[0])]["kind"] = re.sub(r"^(\d+|NZ)\s*[-–]?\s*", "", row[7]).strip()[:40]
        TEXT[row[2]] = text(row[4])
        m, q = rights(TEXT[row[2]])
        r = rows[str(row[0])]
        r["flags"] += [
            x for x in m if x not in r["flags"] and not (x == "rights" and "visa" in r["flags"])
        ]
        r["who"] = q
    return rows


def merge(old, rows, day):
    """old company state + today's good list -> new state"""
    was = old.get("jobs", {})
    n, m = len(rows), len(was)
    if (n == 0 and m > 0) or (m >= 10 and n < m * 0.4):
        held = old.get("held")
        if not held or held["day"] == day or abs(held["n"] - n) > max(2, held["n"] * 0.3):
            return {
                **old,
                "held": {"day": day, "n": n},
                "error": f"{m} jobs became {n}; waiting for a second day",
            }
    base = "checked" not in old  # first ever run: we cannot know what is new
    for k, r in rows.items():
        r["seen"] = was[k]["seen"] if k in was else ("" if base else day)
    closed = {
        k: c
        for k, c in old.get("closed", {}).items()
        if k not in rows
        and (dt.date.fromisoformat(day) - dt.date.fromisoformat(c["on"])).days <= 120
    }
    closed |= {
        k: dict(title=j["title"], url=j["url"], on=day) for k, j in was.items() if k not in rows
    }
    return dict(checked=day, jobs=rows, closed=closed)


def main():
    comps = json.loads((ROOT / "companies.json").read_text())
    f = DATA / "openings.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    day = today()
    out = {}

    def safe(i):
        try:
            return i[0], parse(i[1], download(*i)), None
        except Exception as e:
            return i[0], None, f"{type(e).__name__}: {e}"[:200]

    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(safe, comps.items()))
    for name, rows, err in got:
        prev = old.get(name, {})
        out[name] = {**prev, "error": err} if err else merge(prev, rows, day)
        s = out[name]
        print(
            "ok  " if not s.get("error") else "KEEP",
            name,
            len(s.get("jobs", {})),
            s.get("error", ""),
        )
    DATA.mkdir(exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))
    tmp.replace(f)
    ADS.parent.mkdir(parents=True, exist_ok=True)
    ADS.write_text(
        json.dumps(
            {
                f"{n}:{k}": dict(title=j["title"], body=TEXT[j["url"]], level=j["level"], day=day)
                for n, s in out.items()
                for k, j in s.get("jobs", {}).items()
                if TEXT.get(j["url"])
            },
            ensure_ascii=False,
        )
    )
    h = DATA / "history.jsonl"
    lines = [
        l for l in (h.read_text().splitlines() if h.exists() else []) if json.loads(l)["day"] != day
    ]
    for n, s in out.items():
        if s.get("checked") == day:
            lines.append(
                json.dumps(
                    dict(
                        day=day,
                        company=n,
                        open=len(s["jobs"]),
                        new=sum(j["seen"] == day for j in s["jobs"].values()),
                        closed=sum(c["on"] == day for c in s["closed"].values()),
                    )
                )
            )
    h.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
