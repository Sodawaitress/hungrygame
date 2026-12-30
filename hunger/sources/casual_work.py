"""Chips: farm, kitchen, hotel and trade work that starts soon. Skilled jobs are shown too, and marked: people decide for themselves. Writes data/casual.json, facts and link only.
 - jobs.picknz.co.nz and seasonaljobs.co.nz: pages listed in their public sitemaps, facts from the JobPosting data each page carries for search engines, or from the page's own fact lines.
 - Accor hotels: the public SmartRecruiters feed.
Only new or changed pages are read, one at a time to each site. A source that fails keeps its last good list."""

import datetime as dt
import hashlib
import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from hunger.paths import DATA, today
from hunger.reading.ad_facts import plain_text, who_can_apply
from hunger.reading.demands import RULES_VERSION, read_demands
from hunger.reading.employer import employer_sentence

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; daily job page)"}
SKILLED = re.compile(
    r"\b(manager|management|supervisor|senior|lead(er|ing)?|2ic|chef|engineer|electrician|mechanic|technician|director|head|nurse|foreman|auditor|accountant|experienced|qualified|certified|specialist|marketing|developer|teacher|operator|driver|winemaker|viticulturist|agronomist|partner|administrator|carpenter|hammerhand|builder|scaffold(er|ing)?|skilled|electrical|commis|legal|accounts?|finance|caregiver|healthcare)s?\b|\btrades?(people|person)",
    re.I,
)
NOT_A_JOB = re.compile(
    r"for accommodation|accommodation for work|volunteer|expressions? of interest|\bEOI\b|\bRSE\b",
    re.I,
)  # no wage, no opening yet, or closed to the public
MAX_AGE, MAX_PAGES = 45, 130
MINIMUM_WAGE = 23.95  # adult minimum wage since 1 April 2026; changes every April


def fetch(url):
    reply = requests.get(url, headers=HEADERS, timeout=20)
    reply.raise_for_status()
    return reply


def job_posting(page_html):
    for block in re.findall(
        r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page_html, re.S
    ):
        try:
            data = json.loads(block, strict=False)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else data.get("@graph", [data]):
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item


def ad_lines(page_html):
    """the ad itself with its lines kept, without the site's menus and the cut-off summary"""
    body = plain_text(
        re.sub(r"<!--.*?-->|<(script|style|select).*?</\1>", "", page_html, flags=re.S)
    )
    body = re.sub(r"\n[ \t]+", "\n", body)
    found = re.search(r"\nJob Description\n(.*?)(?=\nKeyskills\n|\n ?Similar Jobs|$)", body, re.S)
    return found[1].strip() if found else ""


def posting_from_text(page_html, changed):
    """seasonaljobs pages without JobPosting data: title, employer, place, experience and pay lines -> the same shape"""
    words = re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(r"<(script|style|select).*?</\1>|<[^>]+>", " ", page_html, flags=re.S)
        ),
    )
    heading = re.search(r"<title>\s*(.*?)\s*/\s*Seasonal Jobs", page_html, re.S)
    found = heading and re.search(
        r"Job Details (?:--> )?"
        + re.escape(re.sub(r"\s+", " ", html.unescape(heading[1])))
        + r"\s+(.{2,90}?) • (.{2,120}?) Experience (?:--> )?(.{0,60}?) Salary (?:--> )?(.{0,160}?) Posted:(.*)",
        words,
    )
    if not found:
        return None
    return {
        "@type": "JobPosting",
        "title": html.unescape(heading[1]),
        "hiringOrganization": found[1],
        "jobLocation": {
            "address": {
                "addressLocality": next(
                    (
                        part.strip()
                        for part in found[2].split(",")[:-1]
                        if not re.search(r"\d|^\s*mobile", part, re.I)
                    ),
                    "",
                ),
                "addressCountry": found[2].split(",")[-1].strip(),
            }
        },
        "datePosted": changed[:10],
        "experienceRequirements": found[3],
        "description": found[5],
        "lined": ad_lines(page_html),
        "pay": found[4],
    }


def pay_by_hour(pay):
    amounts = [
        float(amount)
        for amount in re.findall(r"\$? ?(\d\d(?:\.\d{1,2})?)(?![\d%,])", str(pay or ""))
        if 23 <= float(amount) <= 60
    ]
    return f"${min(amounts):.2f} an hour".replace(".00", "") if amounts else ""


def clean(words):
    return re.sub(
        r"\s+", " ", re.sub(r"[|!$*]{1,}", " ", html.unescape(html.unescape(str(words or ""))))
    ).strip(" -–,")


def town_and_country(posting):
    location = posting.get("jobLocation") or {}
    location = location[0] if isinstance(location, list) and location else location
    address = location.get("address") if isinstance(location, dict) else location
    if isinstance(address, str):
        parts = [
            part.strip()
            for part in address.split(",")
            if part.strip() and not re.search(r"\d|new zealand", part, re.I)
        ]
        return parts[-1] if parts else "", "NZ" if re.search("new zealand", address, re.I) else ""
    address = address or {}
    return clean(address.get("addressLocality") or address.get("addressRegion")), str(
        address.get("addressCountry") or ""
    )


def job_row(posting, url):
    """JobPosting -> our row, or None when it is not a paid job in New Zealand"""
    title = clean(posting.get("title"))
    town, country = town_and_country(posting)
    body = f"{posting.get('experienceRequirements') or ''} {re.sub(r'<[^>]+>', ' ', html.unescape(posting.get('description') or ''))}"
    no_experience = bool(
        re.search(
            r"no (previous |prior )?experience (is )?(required|needed|necessary|reqd)|(full )?training (is |will be )?(provided|given)",
            body,
            re.I,
        )
    )
    employer = posting.get("hiringOrganization") or {}
    years_asked = re.search(
        r"\d\+? ?(years?|yrs?)", str(posting.get("experienceRequirements") or ""), re.I
    )
    marks, quote = who_can_apply(
        plain_text(posting.get("description"))
        + "\n"
        + str(posting.get("experienceRequirements") or "")
    )
    if (
        not title
        or NOT_A_JOB.search(title)
        or (country and not re.search(r"NZ|New Zealand", country, re.I))
    ):
        return None
    return dict(
        title=title,
        employer=clean(employer.get("name") if isinstance(employer, dict) else employer)
        or "Employer named in the ad",
        city=town,
        url=url,
        posted=str(posting.get("datePosted") or "")[:10],
        until=str(posting.get("validThrough") or "")[:10],
        pay=pay_by_hour(posting.get("pay")),
        flags=(
            ["skill"]
            if SKILLED.search(title) or (years_asked and not no_experience)
            else ["noexp"]
            if no_experience
            else []
        )
        + marks,
        who=quote,
        asks=read_demands(posting.get("lined") or plain_text(posting.get("description"))),
        us=employer_sentence(
            plain_text(posting.get("description")),
            clean(employer.get("name") if isinstance(employer, dict) else employer) or "?",
        ),
        rules=RULES_VERSION,
    )


def read_board(sitemap, page, before, day):
    """read the sitemap, then only pages not read before or changed since"""
    pages = re.findall(
        r"<loc>\s*(.*?)\s*</loc>(?:\s*<lastmod>(.*?)</lastmod>)?", fetch(sitemap).text, re.S
    )
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=MAX_AGE)).isoformat()
    pages = sorted(
        (
            (url, changed)
            for url, changed in pages
            if re.search(page, url) and changed[:10] >= since
        ),
        key=lambda page: page[1],
        reverse=True,
    )
    if not pages:
        raise ValueError("sitemap has no jobs")
    rows, pages_read = {}, 0
    for url, changed in pages:
        key = hashlib.sha1(url.encode()).hexdigest()[:10]
        known = before.get(key)
        if (
            known
            and known["mod"] == changed
            and (not known["row"] or known["row"].get("rules") == RULES_VERSION)
        ):
            rows[key] = known
            continue
        if pages_read >= MAX_PAGES:  # over the daily limit: keep what we know, read it another day
            if known and known["mod"] == changed:
                rows[key] = known
            continue
        pages_read += 1
        time.sleep(0.3)
        try:
            page_html = fetch(url).text
            posting = job_posting(page_html) or posting_from_text(page_html, changed)
        except requests.RequestException:
            if known:
                rows[key] = known
            continue
        rows[key] = dict(mod=changed, row=posting and job_row(posting, url))
    return rows


def read_hotels(before, day):
    postings = fetch(
        "https://api.smartrecruiters.com/v1/companies/AccorHotel/postings?country=nz&limit=100"
    ).json()["content"]
    rows = {}
    for hotel_job in postings:
        title = clean(hotel_job["name"])
        level = (hotel_job.get("experienceLevel") or {}).get("label")
        if NOT_A_JOB.search(title):
            continue
        before_row = (before.get("a" + hotel_job["id"]) or {}).get("row") or {}
        kept = {key: before_row[key] for key in ("asks", "who", "us", "rules") if key in before_row}
        marks = [mark for mark in before_row.get("flags", []) if mark != "skill"]
        if (
            before_row.get("rules") != RULES_VERSION
        ):  # the list has no ad text: open each new ad once
            time.sleep(0.3)
            try:
                sections = fetch(
                    "https://api.smartrecruiters.com/v1/companies/AccorHotel/postings/"
                    + hotel_job["id"]
                ).json()["jobAd"]["sections"]
                texts = {
                    key: plain_text((sections.get(key) or {}).get("text"))
                    for key in ("jobDescription", "qualifications", "additionalInformation")
                }
                marks, quote = who_can_apply("\n".join(texts.values()))
                kept = dict(
                    asks=read_demands(
                        texts["jobDescription"]
                        + "\nRequirements:\n"
                        + texts["qualifications"]
                        + "\nAbout us:\n"
                        + texts["additionalInformation"]
                    ),
                    who=quote,
                    rules=RULES_VERSION,
                )
            except (requests.RequestException, KeyError, ValueError):
                pass
        part_time = (hotel_job.get("typeOfEmployment") or {}).get("label") == "Part-time"
        rows["a" + hotel_job["id"]] = dict(
            mod="",
            row=dict(
                title=title + (" (part time)" if part_time and "part" not in title.lower() else ""),
                employer="Accor hotels",
                city=hotel_job["location"]["city"]
                if not re.search(r"\d", hotel_job["location"]["city"])
                else "Auckland",
                url=f"https://jobs.smartrecruiters.com/AccorHotel/{hotel_job['id']}",
                posted=hotel_job["releasedDate"][:10],
                until="",
                pay="",
                flags=(
                    ["skill"]
                    if SKILLED.search(title)
                    or level in ("Executive", "Director", "Mid-Senior Level")
                    else []
                )
                + marks,
                **kept,
            ),
        )
    if not rows:
        raise ValueError("no hotel jobs")
    return rows


SOURCES = {
    "picknz": lambda o, d: read_board(
        "https://jobs.picknz.co.nz/job-sitemap.xml", r"/job/[^/]+", o, d
    ),
    "seasonaljobs": lambda o, d: read_board(
        "https://seasonaljobs.co.nz/sitemap.xml", r"co\.nz/\d+/", o, d
    ),
    "accor": read_hotels,
}


def main():
    file = DATA / "casual.json"
    before = json.loads(file.read_text()) if file.exists() else {}
    day = today()

    def read_source(name):
        before_source = before.get(name, {})
        try:
            return name, dict(
                checked=day, error=None, pages=SOURCES[name](before_source.get("pages", {}), day)
            )
        except Exception as error:
            return name, dict(
                checked=before_source.get("checked", ""),
                error=type(error).__name__,
                pages=before_source.get("pages", {}),
            )

    with ThreadPoolExecutor(3) as pool:
        after = dict(pool.map(read_source, SOURCES))
    file.write_text(json.dumps(after, ensure_ascii=False, indent=1, sort_keys=True))
    for name, source in after.items():
        print(
            name,
            len(source["pages"]),
            "read,",
            sum(bool(page["row"]) for page in source["pages"].values()),
            "jobs",
            source["error"] or "",
        )


def open_now(day):
    file = DATA / "casual.json"
    seen, jobs = set(), {}
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=MAX_AGE)).isoformat()
    for name, source in (json.loads(file.read_text()) if file.exists() else {}).items():
        if (
            not source["checked"]
            or (dt.date.fromisoformat(day) - dt.date.fromisoformat(source["checked"])).days > 7
        ):
            continue
        for key, page in sorted(
            source["pages"].items(),
            key=lambda page: (page[1]["row"] or {}).get("posted", ""),
            reverse=True,
        ):
            job = page["row"]
            same_job = job and (job["employer"].lower(), job["title"].lower(), job["city"])
            if (
                job
                and job["posted"] >= since
                and (not job["until"] or job["until"] >= day)
                and same_job not in seen
            ):
                seen.add(same_job)
                jobs["c:" + key] = {
                    **job,
                    "ok": source["checked"],
                    "flags": job["flags"]
                    + (
                        ["lowpay"]
                        if job["pay"] and float(job["pay"][1:].split()[0]) < MINIMUM_WAGE
                        else []
                    ),
                }
    return jobs


if __name__ == "__main__":
    main()
