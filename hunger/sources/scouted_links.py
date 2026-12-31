"""Look once a day at each scouted ad on the employer's own site: still there, gone, or cannot tell. Never SEEK or LinkedIn."""

import json
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import requests

from hunger.paths import DATA, read_json, today
from hunger.reading.ad_facts import plain_text
from hunger.reading.closing_day import closing_days
from hunger.reading.demands import RULES_VERSION, read_demands
from hunger.reading.employer import employer_sentence
from hunger.sources.casual_work import job_posting
from hunger.writing.employer_line import PAGES

NEVER_VISIT = re.compile(r"//([^/]*\.)?(seek|linkedin|trademe|indeed)\.", re.I)
# reposting sites keep pages up after the job is gone, so a live page there proves nothing
REPOSTING_SITES = re.compile(
    r"dreamworkhq|employmenthero|ziprecruiter|applywave|freehire|kumaravine|bebee|y-axis|climatechangejobs|zeil|prosple|blackbird|camd\.org|patronage|conservationjobboard|wildlabs|museumsaotearoa|thebigidea|etnz",
    re.I,
)
SAYS_CLOSED = re.compile(
    r"(no longer (available|accepting|open|exists)|has been filled|(vacancy|job|position|listing|role) (has |is )?(now )?(closed|expired)(?! or )|applications (are |have )?(now )?closed)",
    re.I,
)


def text_around_job(page_html):
    """the page's text without menus, scripts and footers"""
    return plain_text(
        re.sub(
            r"<!--.*?-->|<(script|style|nav|header|footer|select).*?</\1>",
            "",
            page_html,
            flags=re.S,
        )
    )


def demands_on_page(page_html):
    """what the employer's own page asks for: the job data it carries for search engines, else only lines under a clear heading"""
    body = plain_text((job_posting(page_html) or {}).get("description"))
    found = read_demands(body) if len(body) > 200 else None
    if not found:
        if re.search(r"required cookies|cookies are required", body or page_html, re.I):
            page_html = re.sub(r"(?is)<div[^>]*(cookie|consent).*", "", page_html)
        found = read_demands(text_around_job(page_html), strict=True)
    if not found or not (found["needs"] or found["licence"]):
        return None
    return None if "cookie" in json.dumps(found).lower() else found


demands_read, employer_says, page_texts, closing = {}, {}, {}, {}


def main_text(page_html):
    body = plain_text((job_posting(page_html) or {}).get("description"))
    return body if len(body) > 200 else text_around_job(page_html)


def days_it_closes(page_html, is_employers_site):
    """the days in the page's own words; the employer's data for search engines when the words give none"""
    days = closing_days(plain_text(re.sub(r"<(script|style).*?</\1>", " ", page_html, flags=re.S)))
    until = str((job_posting(page_html) or {}).get("validThrough") or "")[:10]
    if not days and is_employers_site and re.fullmatch(r"20\d\d-\d\d-\d\d", until):
        return [until]
    return days


def visit(ad):
    try:
        reply = requests.get(
            ad["url"],
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily link check)"},
            timeout=15,
        )
    except requests.RequestException:
        return "?"
    if "charset" not in reply.headers.get("content-type", ""):
        reply.encoding = "utf-8"
    if reply.status_code in (404, 410):
        return "gone"
    if reply.status_code != 200:
        return "?"
    page_words = re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", reply.text, flags=re.S)
    names_the_job = all(
        word in page_words.lower()
        for word in re.findall(r"[a-zāēīōū]{4,}", ad["title"].lower())[:3]
    )
    first_word = re.escape(ad["title"].split()[0])
    if SAYS_CLOSED.search(page_words) or re.search(rf"\bCLOSED\W{{1,5}}{first_word}", page_words):
        return "gone" if names_the_job or len(page_words) < 6000 else "?"
    if names_the_job:
        is_employers_site = not REPOSTING_SITES.search(ad["url"])
        closing[ad["url"]] = days_it_closes(reply.text, is_employers_site)
        demands_read[ad["url"]] = demands_on_page(reply.text)
        body = main_text(reply.text)
        employer_says[ad["url"]] = employer_sentence(body, ad["employer"], is_employers_site)
        if is_employers_site:
            page_texts[ad["url"]] = dict(who=ad["employer"], body=body)
            return "ok"
    return "?"


def pages_to_visit(ads, before, day):
    """site -> the ads to look at there"""
    sites = defaultdict(list)
    for key, ad in ads.items():
        known_closed = before.get(key, {}).get("gone") or (ad["closes"] and ad["closes"] < day)
        if not known_closed and not NEVER_VISIT.search(ad["url"]):
            sites[ad["url"].split("/")[2]].append(key)
    return sites


def visit_all(ads, sites):
    """[(ad, 'ok' / 'gone' / '?')], one request at a time to any one site"""

    def visit_site(site):
        answers = []
        for key in sites[site][:25]:
            answers.append((key, visit(ads[key])))
            time.sleep(1)
        return answers

    with ThreadPoolExecutor(12) as pool:
        return [answer for answers in pool.map(visit_site, sites) for answer in answers]


def forget_shared_pages(ads):
    """one page for several jobs: whose demands are they? leave it"""
    urls = [ad["url"] for ad in ads.values()]
    for url in list(demands_read):
        same = sum(demands_read[url] == found for found in demands_read.values())
        if urls.count(url) > 1 or same > 1:
            demands_read[url] = None


def new_entry(old, status, url, day):
    """what we know about one link after today's visit"""
    entry = dict(old)
    if status == "ok":
        entry = {"ok": day}
    elif status == "gone":  # believed when a second day agrees
        if entry.get("miss") and entry["miss"] != day:
            entry["gone"] = day
        else:
            entry["miss"] = entry.get("miss", day)
    # no answer proves nothing: an earlier "looks closed" stays until the ad is really seen again
    if closing.get(url) or old.get("closes"):
        entry["closes"] = closing.get(url) or old["closes"]
    sentence = (employer_says.get(url) if status != "gone" else "") or old.get("us")
    if sentence:
        entry["us"] = sentence
    if status != "gone" and demands_read.get(url):
        entry["asks"], entry["rules"] = demands_read[url], RULES_VERSION
    elif old.get("rules") == RULES_VERSION:
        entry["asks"], entry["rules"] = old["asks"], RULES_VERSION
    return entry


def main():
    file, day = DATA / "links.json", today()
    ads = json.loads((DATA / "scout.json").read_text())
    before = read_json(file)
    answers = visit_all(ads, pages_to_visit(ads, before, day))
    forget_shared_pages(ads)
    after = {key: entry for key, entry in before.items() if key in ads}
    for key, status in answers:
        after[key] = new_entry(before.get(key, {}), status, ads[key]["url"], day)
    # read by employer_line.py in the same run, never committed
    PAGES.parent.mkdir(exist_ok=True)
    PAGES.write_text(json.dumps(page_texts, ensure_ascii=False))
    file.write_text(json.dumps(after, indent=1, sort_keys=True))
    count = {
        status: sum(answer[1] == status for answer in answers) for status in ("ok", "gone", "?")
    }
    print(count, "of", len(ads))


if __name__ == "__main__":
    main()
