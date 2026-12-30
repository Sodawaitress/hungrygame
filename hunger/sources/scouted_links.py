"""Look once a day at each scouted ad on the employer's own site: still there, gone, or cannot tell. Never SEEK or LinkedIn."""

import json, re, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests
from hunger.paths import DATA, today
from hunger.reading.ad_facts import text
from hunger.sources.casual_work import posting
from hunger.reading.demands import needs, RULES
from hunger.reading.employer import who
from hunger.writing.employer_line import PAGES

SKIP = re.compile(r"//([^/]*\.)?(seek|linkedin|trademe|indeed)\.", re.I)
# reposting sites keep pages up after the job is gone, so a live page there proves nothing
REPOST = re.compile(
    r"dreamworkhq|employmenthero|ziprecruiter|applywave|freehire|kumaravine|bebee|y-axis|climatechangejobs|zeil|prosple|blackbird|camd\.org|patronage|conservationjobboard|wildlabs|museumsaotearoa|thebigidea|etnz",
    re.I,
)
GONE = re.compile(
    r"(no longer (available|accepting|open|exists)|has been filled|(vacancy|job|position|listing|role) (has |is )?(now )?(closed|expired)(?! or )|applications (are |have )?(now )?closed)",
    re.I,
)


def ad(h):
    """what the employer's own page asks for: the job data it carries for search engines, else only lines under a clear heading"""
    x = posting(h)
    b = text((x or {}).get("description"))
    a = needs(b) if len(b) > 200 else None
    if not a and re.search(r"required cookies|cookies are required", b or h, re.I):
        h = re.sub(r"(?is)<div[^>]*(cookie|consent).*", "", h)
    a = a or needs(
        text(
            re.sub(
                r"<!--.*?-->|<(script|style|nav|header|footer|select).*?</\1>", "", h, flags=re.S
            )
        ),
        strict=True,
    )
    return (
        a if a and (a["needs"] or a["licence"]) and "cookie" not in json.dumps(a).lower() else None
    )


READ, US, BODY = {}, {}, {}


def page(h):
    b = text((posting(h) or {}).get("description"))
    return (
        b
        if len(b) > 200
        else text(
            re.sub(
                r"<!--.*?-->|<(script|style|nav|header|footer|select).*?</\1>", "", h, flags=re.S
            )
        )
    )


def look(r):
    try:
        x = requests.get(
            r["url"],
            headers={"User-Agent": "Mozilla/5.0 (compatible; daily link check)"},
            timeout=15,
        )
    except requests.RequestException:
        return "?"
    if "charset" not in x.headers.get("content-type", ""):
        x.encoding = "utf-8"
    if x.status_code in (404, 410):
        return "gone"
    if x.status_code != 200:
        return "?"
    t = re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", x.text, flags=re.S)
    has = all(w in t.lower() for w in re.findall(r"[a-zāēīōū]{4,}", r["title"].lower())[:3])
    if GONE.search(t):
        return "gone" if has or len(t) < 6000 else "?"
    if has:
        READ[r["url"]] = ad(x.text)
        own = not REPOST.search(r["url"])
        b = page(x.text)
        US[r["url"]] = who(b, r["employer"], own)
        BODY.update({r["url"]: dict(who=r["employer"], body=b)} if own else {})
    return "ok" if has and not REPOST.search(r["url"]) else "?"


def main():
    rows = json.loads((DATA / "scout.json").read_text())
    f = DATA / "links.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    day = today()
    hosts = defaultdict(list)
    for k, r in rows.items():
        if (
            not SKIP.search(r["url"])
            and not old.get(k, {}).get("gone")
            and (not r["closes"] or r["closes"] >= day)
        ):
            hosts[r["url"].split("/")[2]].append(k)

    def one(h):  # one request at a time to any one site
        o = []
        for k in hosts[h][:25]:
            o.append((k, look(rows[k])))
            time.sleep(1)
        return o

    with ThreadPoolExecutor(12) as ex:
        seen = [x for h in ex.map(one, hosts) for x in h]
    new = {k: v for k, v in old.items() if k in rows}
    urls = [r["url"] for r in rows.values()]
    for u in list(READ):  # one page for several jobs: whose demands are they? leave it
        if urls.count(u) > 1 or sum(READ[u] == a for a in READ.values()) > 1:
            READ[u] = None
    for k, s in seen:
        v = dict(new.get(k, {}))
        if s == "ok":
            v = {"ok": day}
        elif s == "gone":  # believed when a second day agrees
            if v.get("miss") and v["miss"] != day:
                v["gone"] = day
            else:
                v["miss"] = v.get("miss", day)
        # no answer proves nothing: an earlier "looks closed" stays until the ad is really seen again
        us = US.get(rows[k]["url"]) if s != "gone" else ""
        us = us or old.get(k, {}).get("us")
        if us:
            v["us"] = us
        new[k] = v
        if s != "gone" and READ.get(rows[k]["url"]):
            v["asks"], v["rules"] = READ[rows[k]["url"]], RULES
        elif old.get(k, {}).get("rules") == RULES:
            v["asks"], v["rules"] = old[k]["asks"], RULES
    PAGES.parent.mkdir(exist_ok=True)
    PAGES.write_text(
        json.dumps(BODY, ensure_ascii=False)
    )  # read by voice.py in the same run, never committed
    f.write_text(json.dumps(new, indent=1, sort_keys=True))
    print({s: sum(x[1] == s for x in seen) for s in ("ok", "gone", "?")}, "of", len(rows))


if __name__ == "__main__":
    main()
