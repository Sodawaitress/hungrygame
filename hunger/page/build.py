"""data/*.json + companies.py -> site/index.html. Ads the model has not written yet still appear, built from facts alone.

Employers come in two kinds: a few whose whole job feed is read (feed_employers), and everyone else,
gathered from single ads (scouted, casual and unusual work)."""

import datetime as dt
import hashlib
import json
import re
import shutil

from hunger.page.companies import BARE, COMPANIES, HAVE, INZ_CHECKED, KIND
from hunger.page.plates import RUNNING_LOW, guess_plates
from hunger.page.project_guide import PROJECTS
from hunger.page.webpage import join_page
from hunger.paths import ADS, DATA, ROOT, read_json, today, write_json
from hunger.reading.ad_facts import SKILLS, read_facts
from hunger.reading.demands import read_demands, with_ids
from hunger.reading.employer import employer_sentence
from hunger.sources.casual_work import open_now
from hunger.sources.job_moves import read_moves, replay
from hunger.sources.scouted_links import NEVER_VISIT, REPOSTING_SITES
from hunger.writing.job_lines import ad_signature

HOSTED = re.compile(
    r"smartrecruiters|ashbyhq|applynow|qjumpers|staffcv|careercentre|icims|jobs\.govt\.nz|myworkday|lever\.co|greenhouse",
    re.I,
)
TOWNS = ("Auckland", "Wellington", "Christchurch")
PLATES = ("chips", "chicken", "cake", "champignon")
DAYS_UNSEEN = 21  # an ad nobody has seen for this long is taken off

# the picture for an employer: the first line of work its job titles or name mention
SCENES = [
    ("drone", r"gis|geospatial|spatial|drone|uav|survey|sensor"),
    (
        "bird",
        r"ranger|biodivers|conserv|ecolog|(?<!house)(?<!house[ -])(?<!book)(?<!book[ -])(?<!shop)(?<!store)(?<!time)keeper|animal|penguin|game officer|whale|captain",
    ),
    ("museum", r"residen|mural|museum|curator|collection|exhibition|gallery|heritage|preparator"),
    ("stage", r"theatre|event|\bav\b|production|film|drama|venue"),
    ("kids", r"educat|tutor|teacher|learning|lecturer|kaiako|school"),
    (
        "plant",
        r"\bpick|orchard|cherr|berr|fruit|packhouse|harvest|vineyard|garden|horticult|nursery|environment|plant|forest|arborist|vegetation|farm",
    ),
    ("rock", r"geolog|laborator|scien|metallurg|geomorph|water"),
    ("dress", r"design|art|brand|content|marketing|merchandis"),
    ("chart", r"data|analyst|insight|software|developer|system|\bai\b"),
]
SAME_EMPLOYER = {
    "MPI": "Ministry for Primary Industries",
    "MSD": "Ministry of Social Development",
    "Auckland International Airport": "Auckland Airport",
    "Auckland War Memorial Museum": "Auckland Museum",
    "Aratoi Wairarapa Museum of Art and History": "Aratoi Wairarapa Museum",
}


class Words:
    """What was read out of the ads and written about them. What was used today is kept for tomorrow,
    so a feed that fails keeps yesterday's lines."""

    def __init__(self):
        self.ads = read_json(ADS)
        self.written = read_json(DATA / "copy.json")
        self.lines_before = read_json(DATA / "written.json")
        self.demands_before = read_json(DATA / "asks.json")
        self.lines_used, self.demands_used = {}, {}

    def lines(self, job_id):
        """the short lines the model wrote; {} when there are none"""
        ad = self.ads.get(job_id)
        if ad:
            found = self.written.get(ad_signature(ad["title"], ad["body"]))
        else:
            found = self.lines_before.get(job_id)
        if not found or "do" not in found:
            return {}
        self.lines_used[job_id] = {part: found[part] for part in ("hook", "do", "need")}
        return self.lines_used[job_id]

    def demands(self, job_id):
        ad = self.ads.get(job_id)
        found = read_demands(ad["body"]) if ad else self.demands_before.get(job_id)
        if found is not None:
            self.demands_used[job_id] = found
        return demands_shown(job_id, found)

    def employer(self, name, jobs):
        """the first sentence in their own ads that says who they are"""
        for job in jobs:
            if job["id"] in self.ads:
                sentence = employer_sentence(self.ads[job["id"]]["body"], name)
                if sentence:
                    return sentence
        return ""

    def save(self):
        write_json(DATA / "asks.json", self.demands_used)
        write_json(DATA / "written.json", self.lines_used)


def demands_shown(job_id, found, skilled=False):
    """what this ad asks for; {} when it was not read, empty lists when it was read and says nothing"""
    if found is None:
        return {}
    demands = with_ids(job_id, found)
    if demands["needs"] or demands["licence"]:
        return demands
    # never "asks for nothing" when something says otherwise
    return {} if skilled or found["needs"] or found["licence"] else demands


# ---- employers whose whole feed is read
def feed_job(job_id, job, words, by_hand):
    return {
        **dict(
            id=job_id,
            en=job["title"],
            url=job["url"],
            posted=job["posted"],
            seen=job["seen"],
            pay=job["pay"],
            deadline=job["deadline"],
            flags=job["flags"],
            who=job.get("who"),
            level=job["level"],
            cat=job["kind"],
            where=job["places"],
            want=job["tags"],
            auto=True,
        ),
        **words.lines(job_id),
        **words.demands(job_id),
        **by_hand,
    }


def key_of(title, jobs):
    """the open job with this title, or else one whose title starts with it"""
    exact = (key for key, job in jobs.items() if job["title"] == title)
    starts = (key for key, job in jobs.items() if job["title"].startswith(title))
    return next(exact, None) or next(starts, None)


def introduced_jobs(company, jobs, words, old_likes):
    """the jobs with a hand-written introduction, while they are open -> (jobs for the page, their keys)"""
    shown, used = [], set()
    for position, intro in enumerate(company["roles"]):
        assert set(intro["want"]) <= set(HAVE) and set(intro["kind"]) <= set(KIND), intro["match"]
        key = key_of(intro["match"], jobs)
        if not key:
            print("closed, copy unused:", company["name"], intro["match"])
            continue
        used.add(key)
        job_id = f"{company['id']}:{key}"
        old_likes[f"{company['id']}-{position}"] = job_id
        higher = [jobs[up] for up in (key_of(title, jobs) for title in intro["up"]) if up]
        by_hand = {
            **{name: value for name, value in intro.items() if name != "match"},
            "auto": False,
            "up": [dict(t=job["title"], url=job["url"]) for job in higher],
        }
        shown.append(feed_job(job_id, jobs[key], words, by_hand))
    return shown, used


def feed_employer(company, state, words, old_likes):
    """one company for the page, or None when nothing is open there"""
    jobs = state["jobs"]
    shown, used = introduced_jobs(company, jobs, words, old_likes)
    for key, job in jobs.items():
        if key not in used:
            shown.append(feed_job(f"{company['id']}:{key}", job, words, {}))
    if not shown:
        print("nothing open:", company["id"])
        return None
    kinds = len({job["title"] for job in jobs.values()})
    places = [place for job in jobs.values() for place in job["places"]]
    towns = sorted(town for town in TOWNS if any(town in place for place in places))
    return {
        **company,
        "roles": shown,
        "open": kinds,
        "place": company.get("place") or ", ".join(towns) or "New Zealand",
        "hook": company.get("hook") or f"{kinds} kinds of jobs open in New Zealand",
        "line": company.get("line") or "",
        "us": words.employer(company["name"], shown),
        "checked": state["checked"],
        "failed": bool(state.get("error")),
    }


def feed_employers(words, old_likes, closed):
    companies = [
        *COMPANIES,
        *(
            dict(
                id=key, name=name, site=site, src=site, scene="chart", about=[], people=[], roles=[]
            )
            for key, (name, site) in BARE.items()
        ),
    ]
    openings = json.loads((DATA / "openings.json").read_text())
    shown = []
    for company in companies:
        state = openings.get(company["id"])
        if not state or "jobs" not in state:
            print("no data yet:", company["id"])
            continue
        for key, job in state["closed"].items():
            closed[f"{company['id']}:{key}"] = job["on"]
        employer = feed_employer(company, state, words, old_likes)
        if employer:
            shown.append(employer)
    return shown


# ---- everyone else, one ad at a time. `last`, `own`, `us`, `easy` and `odd` are only for this file
def single_job(job_id, ad, **more):
    return {
        **dict(
            id=job_id,
            en=ad["title"],
            url=ad["url"],
            level="",
            cat="",
            where=[ad["city"]] if ad["city"] else [],
            want=[],
            auto=True,
        ),
        **more,
    }


def scouted_jobs(day, known, links, closed):
    """ads seen by the daily scout. One that looks closed is held back at once and called closed when a second day agrees"""
    for key, ad in read_json(DATA / "scout.json").items():
        employer = SAME_EMPLOYER.get(ad["employer"], ad["employer"])
        link, job_id = links.get(key, {}), "s:" + key
        if link.get("gone"):
            closed[job_id] = link["gone"]
            continue
        last = max(ad["seen"], link.get("ok", ""))
        if (
            link.get("miss")
            or (ad["closes"] and ad["closes"] < day)
            or any(employer.lower().startswith(name) for name in known)
            or (not ad["closes"] and days_between(last, day) > DAYS_UNSEEN)
        ):
            continue
        pay = re.search(r"\s*\(([^()]*\$[^()]*)\)", ad["title"])
        elsewhere = any(rx.search(ad["url"]) for rx in (NEVER_VISIT, REPOSTING_SITES, HOSTED))
        yield (
            employer,
            single_job(
                job_id,
                {**ad, "title": ad["title"].replace(pay[0], "") if pay else ad["title"]},
                posted="",
                seen=ad["first"],
                pay=pay and pay[1],
                deadline=ad["closes"],
                closes=ad["closes"],
                flags=[],
                level=read_facts(ad["title"], "")["level"],
                eye="" if link.get("ok") else ad["seen"],
                own=not elsewhere,
                last=last,
                us=link.get("us") or "",
                **demands_shown(job_id, link.get("asks")),
            ),
        )


def casual_jobs(day):
    for job_id, ad in open_now(day).items():
        yield (
            ad["employer"],
            single_job(
                job_id,
                ad,
                posted=ad["posted"],
                seen="",
                pay=ad["pay"],
                deadline="",
                closes="",
                flags=ad["flags"],
                who=ad.get("who"),
                eye="",
                own=False,
                last=ad["ok"],
                easy=True,
                us=ad.get("us") or "",
                **demands_shown(job_id, ad.get("asks"), "skill" in ad["flags"]),
            ),
        )


def unusual_jobs(day):
    for key, ad in read_json(DATA / "odd.json").get("rows", {}).items():
        if ad["closes"] and ad["closes"] < day:
            continue
        by_hand = {"do": ad["do"], "need": ad["need"]} if "do" in ad else {}
        yield (
            ad["employer"],
            single_job(
                "o:" + key,
                ad,
                posted="",
                seen=ad["first"],
                pay=ad["pay"],
                deadline=ad["closes"],
                closes=ad["closes"],
                flags=ad["flags"],
                eye="" if ad["ok"] == day else ad["ok"],
                own=False,
                last=ad["ok"],
                odd=True,
                **by_hand,
            ),
        )


def days_between(earlier, later):
    return (dt.date.fromisoformat(later) - dt.date.fromisoformat(earlier)).days


def single_employer(name, jobs, links):
    jobs.sort(key=lambda job: job["last"], reverse=True)
    titles = " ".join(job["en"] for job in jobs).lower()
    own_page = next((job["url"] for job in jobs if job["own"]), "")
    confirmed = [
        links.get(job["id"][2:], {}).get("ok") or job["last"] for job in jobs if not job["eye"]
    ]
    sentences = [job.pop("us", "") for job in jobs]
    return dict(
        id="e-" + hashlib.sha1(name.lower().encode()).hexdigest()[:8],
        name=name,
        place=", ".join(dict.fromkeys(town for job in jobs for town in job["where"])),
        scene=next(
            (scene for scene, rx in SCENES if re.search(rx, titles + " " + name.lower())), "town"
        ),
        hook=jobs[0]["en"],
        line="",
        us=next(filter(None, sentences), ""),
        about=[],
        people=[],
        site="/".join(own_page.split("/")[:3]) + "/" if own_page else "",
        scout=True,
        open=len(jobs),
        checked=max(confirmed or [jobs[0]["last"]]),
        failed=False,
        roles=jobs,
    )


def single_employers(day, known, closed):
    """ads grouped by who posted them, the most recently seen first"""
    links = read_json(DATA / "links.json")
    by_employer = {}
    for source in (scouted_jobs(day, known, links, closed), casual_jobs(day), unusual_jobs(day)):
        for name, job in source:
            by_employer.setdefault(name, []).append(job)
    newest = sorted(
        by_employer.items(), key=lambda pair: max(job["last"] for job in pair[1]), reverse=True
    )
    return [single_employer(name, jobs, links) for name, jobs in newest]


# ---- finishing touches on every employer
def plates_of(job, company):
    if job.pop("odd", False):
        return ["champignon"]
    easy = ["chips"] if job.pop("easy", False) else []
    guessed = guess_plates(
        job["en"], job.get("pay") or "", job["flags"], bool(company.get("inz")), not job["auto"]
    )
    return list(dict.fromkeys(easy + guessed))


def own_lines():
    """employer -> one line in their own words, where one was found"""
    found = {
        name: dict(line=entry["line"], url=entry["url"])
        for name, entry in read_json(DATA / "voice.json").items()
        if entry.get("line")
    }
    for short, name in SAME_EMPLOYER.items():
        if short in found:
            found[name] = found[short]
    return found


def finish(companies):
    say = own_lines()
    again = {move["id"] for move in replay(read_moves()).values() if move["what"] == "again"}
    for company in companies:
        company["say"] = say.get(company["id"]) or say.get(company["name"])
        for job in company["roles"]:
            job["again"] = job["id"] in again
            job["eat"] = plates_of(job, company)


def save_menu(day, count):
    file = DATA / "menu.jsonl"
    before = file.read_text().splitlines() if file.exists() else []
    lines = [line for line in before if json.loads(line)["day"] != day]
    file.write_text("\n".join([*lines, json.dumps(dict(day=day, **count))]) + "\n")


def write_site(page_data):
    site = ROOT / "site"
    site.mkdir(exist_ok=True)
    for project in PROJECTS:
        shutil.copy(ROOT / "projects" / project["pic"], site / project["pic"])
    half = site / "index.tmp"
    half.write_text(join_page(page_data))
    half.replace(site / "index.html")


def main():
    assert set(SKILLS) <= set(HAVE)
    day, words, old_likes, closed = today(), Words(), {}, {}
    companies = feed_employers(words, old_likes, closed)
    known = {company["name"].lower() for company in companies}
    companies += single_employers(day, known, closed)
    finish(companies)
    jobs = [job for company in companies for job in company["roles"]]
    count = {plate: sum(plate in job["eat"] for job in jobs) for plate in PLATES}
    save_menu(day, count)
    write_site(
        dict(
            day=day,
            have=HAVE,
            kind=KIND,
            companies=companies,
            legacy=old_likes,
            closed=closed,
            market=json.loads((DATA / "market.json").read_text()),
            inz=INZ_CHECKED,
            projects=PROJECTS,
            low=[p for p in count if p != "champignon" and count[p] < RUNNING_LOW],
        )
    )
    words.save()
    read = sum("needs" in job for job in jobs)
    print(
        f"{len(companies)} companies, {len(jobs)} roles, {len(words.lines_used)} written, {read} with what they ask for"
    )


if __name__ == "__main__":
    main()
