"""Once a day: read each company's own public job feed, work out what opened and what closed, keep data/openings.json.

Rules that keep it honest without anyone watching:
 - a feed that fails keeps its last good list and is marked, it never becomes "no jobs";
 - a list that suddenly collapses is held for one run; if the next day agrees, it is believed;
 - a job missing from a good list is closed the same day and remembered for 120 days, for people tracking it.
Only extracted facts are stored, not the ad text."""

import datetime as dt
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from hunger.paths import ADS, DATA, ROOT, read_json, today, write_json
from hunger.reading.ad_facts import IN_NEW_ZEALAND, plain_text, read_facts, who_can_apply

FEED_ADDRESS = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}
TOLD_NO = (401, 403, 404)
DAYS_REMEMBERED = 120

ad_texts = {}  # address of the ad -> its text, for the writer in the same run


def download(name, system):
    for attempt in range(3):
        try:
            reply = requests.get(FEED_ADDRESS[system].format(name), timeout=25)
            reply.raise_for_status()
            return reply.json()
        except (requests.RequestException, ValueError) as error:
            last_error = error
            if getattr(getattr(error, "response", None), "status_code", 0) in TOLD_NO:
                break  # do not push
            time.sleep(2 * (attempt + 1))
    raise last_error


# ---- each job system has its own words for the same things
def from_ashby(item):
    if item.get("isListed") is False:
        return None
    others = item.get("secondaryLocations") or []
    return dict(
        id=item["id"],
        title=item["title"],
        url=item["jobUrl"],
        places=[item.get("location") or ""] + [other.get("location") or "" for other in others],
        posted=item.get("publishedAt"),
        body=item.get("descriptionHtml"),
        pay=(item.get("compensation") or {}).get("compensationTierSummary"),
        deadline=item.get("applicationDeadline"),
        team=item.get("department") or item.get("team"),
    )


def from_greenhouse(item):
    return dict(
        id=item["id"],
        title=item["title"],
        url=item["absolute_url"],
        places=[item["location"]["name"] or ""],
        posted=item.get("first_published") or item.get("updated_at"),
        body=item.get("content"),
        pay=None,
        deadline=item.get("application_deadline"),
        team=((item.get("departments") or [{}])[0] or {}).get("name"),
    )


def from_lever(item):
    about = item["categories"]
    lists = "".join(f"<h3>{part['text']}</h3>{part['content']}" for part in item.get("lists", []))
    created = dt.datetime.fromtimestamp(item["createdAt"] / 1000, dt.timezone.utc)
    return dict(
        id=item["id"],
        title=item["text"],
        url=item["hostedUrl"],
        places=about.get("allLocations") or [about.get("location") or ""],
        posted=created.isoformat(),
        body=item.get("description", "") + lists + item.get("additional", ""),
        pay=None,
        deadline=None,
        team=about.get("department") or about.get("team"),
    )


READERS = {"ashby": from_ashby, "greenhouse": from_greenhouse, "lever": from_lever}


def to_job(ad, places):
    """only facts are kept; the text goes to the writer and is never stored"""
    body = plain_text(ad["body"])
    ad_texts[ad["url"]] = body
    job = dict(
        title=ad["title"].strip(),
        url=ad["url"],
        places=places,
        posted=(ad["posted"] or "")[:10],
        pay=ad["pay"],
        deadline=(ad["deadline"] or "")[:10],
        **read_facts(ad["title"], body),
    )
    if ad["team"]:
        job["kind"] = re.sub(r"^(\d+|NZ)\s*[-–]?\s*", "", ad["team"]).strip()[:40]
    marks, quote = who_can_apply(body)
    already = job["flags"][:]
    for mark in marks:
        if mark not in already and not (mark == "rights" and "visa" in already):
            job["flags"].append(mark)
    job["who"] = quote
    return job


def parse(system, feed):
    """the company's feed -> its jobs in New Zealand, by id"""
    items = feed if isinstance(feed, list) else feed["jobs"]
    if not isinstance(items, list):
        raise ValueError("feed changed shape")
    jobs = {}
    for item in items:
        ad = READERS[system](item)
        places = ad and [place for place in ad["places"] if IN_NEW_ZEALAND.search(place)]
        if not places:
            continue
        if not ad["url"].startswith("https://"):
            raise ValueError("ad link is not https")
        jobs[str(ad["id"])] = to_job(ad, places)
    return jobs


# ---- what changed since yesterday
def collapsed(now, before):
    """a list this much shorter is more often a broken feed than closed jobs"""
    return (now == 0 and before > 0) or (before >= 10 and now < before * 0.4)


def believed(held, now, day):
    """another day gave about the same short list"""
    return held and held["day"] != day and abs(held["n"] - now) <= max(2, held["n"] * 0.3)


def merge(old, jobs, day):
    """old company state + today's good list -> new state"""
    before = old.get("jobs", {})
    if collapsed(len(jobs), len(before)) and not believed(old.get("held"), len(jobs), day):
        return {
            **old,
            "held": {"day": day, "n": len(jobs)},
            "error": f"{len(before)} jobs became {len(jobs)}; waiting for a second day",
        }
    first_run = "checked" not in old  # then nobody can know what is new
    for key, job in jobs.items():
        job["seen"] = before[key]["seen"] if key in before else ("" if first_run else day)

    def age(date):
        return (dt.date.fromisoformat(day) - dt.date.fromisoformat(date)).days

    closed = {
        key: job
        for key, job in old.get("closed", {}).items()
        if key not in jobs and age(job["on"]) <= DAYS_REMEMBERED
    }
    for key, job in before.items():
        if key not in jobs:
            closed[key] = dict(title=job["title"], url=job["url"], on=day)
    return dict(checked=day, jobs=jobs, closed=closed)


def read_company(company):
    name, system = company
    try:
        return name, parse(system, download(name, system)), None
    except Exception as error:  # one company's trouble never stops the others
        return name, None, f"{type(error).__name__}: {error}"[:200]


# ---- what is kept
def save_ads(state, day):
    ads = {
        f"{name}:{key}": dict(
            title=job["title"], body=ad_texts[job["url"]], level=job["level"], day=day
        )
        for name, company in state.items()
        for key, job in company.get("jobs", {}).items()
        if ad_texts.get(job["url"])
    }
    ADS.parent.mkdir(parents=True, exist_ok=True)
    ADS.write_text(json.dumps(ads, ensure_ascii=False))


def save_history(state, day):
    """one line per company per day, also when it runs twice"""
    file = DATA / "history.jsonl"
    before = file.read_text().splitlines() if file.exists() else []
    lines = [line for line in before if json.loads(line)["day"] != day]
    for name, company in state.items():
        if company.get("checked") != day:
            continue
        counts = dict(
            day=day,
            company=name,
            open=len(company["jobs"]),
            new=sum(job["seen"] == day for job in company["jobs"].values()),
            closed=sum(job["on"] == day for job in company["closed"].values()),
        )
        lines.append(json.dumps(counts))
    file.write_text("\n".join(lines) + "\n")


def main():
    companies = json.loads((ROOT / "companies.json").read_text())
    file = DATA / "openings.json"
    old, day, state = read_json(file), today(), {}
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(read_company, companies.items()))
    for name, jobs, error in answers:
        before = old.get(name, {})
        company = {**before, "error": error} if error else merge(before, jobs, day)
        state[name] = company
        problem = company.get("error", "")
        print("KEEP" if problem else "ok  ", name, len(company.get("jobs", {})), problem)
    DATA.mkdir(exist_ok=True)
    write_json(file, state)
    save_ads(state, day)
    save_history(state, day)


if __name__ == "__main__":
    main()
