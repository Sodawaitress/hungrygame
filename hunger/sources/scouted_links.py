"""Look once a day at each scouted ad on the employer's own site: still there, gone, or cannot tell. Never SEEK or LinkedIn."""

import json, re, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests
from hunger.paths import DATA, today
from hunger.reading.ad_facts import plain_text
from hunger.sources.casual_work import job_posting
from hunger.reading.demands import read_demands, RULES_VERSION
from hunger.reading.employer import employer_sentence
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


def demands_on_page(page_html):
    """what the employer's own page asks for: the job data it carries for search engines, else only lines under a clear heading"""
    posting = job_posting(page_html)
    body = plain_text((posting or {}).get("description"))
    found = read_demands(body) if len(body) > 200 else None
    if not found and re.search(r"required cookies|cookies are required", body or page_html, re.I):
        page_html = re.sub(r"(?is)<div[^>]*(cookie|consent).*", "", page_html)
    found = found or read_demands(
        plain_text(
            re.sub(
                r"<!--.*?-->|<(script|style|nav|header|footer|select).*?</\1>",
                "",
                page_html,
                flags=re.S,
            )
        ),
        strict=True,
    )
    return (
        found
        if found
        and (found["needs"] or found["licence"])
        and "cookie" not in json.dumps(found).lower()
        else None
    )


demands_read, employer_says, page_texts = {}, {}, {}


def main_text(page_html):
    body = plain_text((job_posting(page_html) or {}).get("description"))
    return (
        body
        if len(body) > 200
        else plain_text(
            re.sub(
                r"<!--.*?-->|<(script|style|nav|header|footer|select).*?</\1>",
                "",
                page_html,
                flags=re.S,
            )
        )
    )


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
    if SAYS_CLOSED.search(page_words):
        return "gone" if names_the_job or len(page_words) < 6000 else "?"
    if names_the_job:
        demands_read[ad["url"]] = demands_on_page(reply.text)
        is_employers_site = not REPOSTING_SITES.search(ad["url"])
        body = main_text(reply.text)
        employer_says[ad["url"]] = employer_sentence(body, ad["employer"], is_employers_site)
        page_texts.update(
            {ad["url"]: dict(who=ad["employer"], body=body)} if is_employers_site else {}
        )
    return "ok" if names_the_job and not REPOSTING_SITES.search(ad["url"]) else "?"


def main():
    ads = json.loads((DATA / "scout.json").read_text())
    file = DATA / "links.json"
    before = json.loads(file.read_text()) if file.exists() else {}
    day = today()
    hosts = defaultdict(list)
    for key, ad in ads.items():
        if (
            not NEVER_VISIT.search(ad["url"])
            and not before.get(key, {}).get("gone")
            and (not ad["closes"] or ad["closes"] >= day)
        ):
            hosts[ad["url"].split("/")[2]].append(key)

    def visit_site(site):  # one request at a time to any one site
        answers = []
        for key in hosts[site][:25]:
            answers.append((key, visit(ads[key])))
            time.sleep(1)
        return answers

    with ThreadPoolExecutor(12) as pool:
        answers = [answer for site in pool.map(visit_site, hosts) for answer in site]
    after = {key: entry for key, entry in before.items() if key in ads}
    urls = [ad["url"] for ad in ads.values()]
    for url in list(demands_read):  # one page for several jobs: whose demands are they? leave it
        if (
            urls.count(url) > 1
            or sum(demands_read[url] == found for found in demands_read.values()) > 1
        ):
            demands_read[url] = None
    for key, status in answers:
        entry = dict(after.get(key, {}))
        if status == "ok":
            entry = {"ok": day}
        elif status == "gone":  # believed when a second day agrees
            if entry.get("miss") and entry["miss"] != day:
                entry["gone"] = day
            else:
                entry["miss"] = entry.get("miss", day)
        # no answer proves nothing: an earlier "looks closed" stays until the ad is really seen again
        sentence = employer_says.get(ads[key]["url"]) if status != "gone" else ""
        sentence = sentence or before.get(key, {}).get("us")
        if sentence:
            entry["us"] = sentence
        after[key] = entry
        if status != "gone" and demands_read.get(ads[key]["url"]):
            entry["asks"], entry["rules"] = demands_read[ads[key]["url"]], RULES_VERSION
        elif before.get(key, {}).get("rules") == RULES_VERSION:
            entry["asks"], entry["rules"] = before[key]["asks"], RULES_VERSION
    PAGES.parent.mkdir(exist_ok=True)
    PAGES.write_text(
        json.dumps(page_texts, ensure_ascii=False)
    )  # read by voice.py in the same run, never committed
    file.write_text(json.dumps(after, indent=1, sort_keys=True))
    print(
        {status: sum(answer[1] == status for answer in answers) for status in ("ok", "gone", "?")},
        "of",
        len(ads),
    )


if __name__ == "__main__":
    main()
