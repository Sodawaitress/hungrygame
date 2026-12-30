"""Chips: farm, kitchen, hotel and trade work that starts soon. Skilled jobs are shown too, and marked: people decide for themselves. Writes data/casual.json, facts and link only.
 - jobs.picknz.co.nz and seasonaljobs.co.nz: pages listed in their public sitemaps, facts from the JobPosting data each page carries for search engines, or from the page's own fact lines.
 - Accor hotels: the public SmartRecruiters feed.
Only new or changed pages are read, one at a time to each site. A source that fails keeps its last good list."""

import datetime as dt, hashlib, html, json, re, time
from concurrent.futures import ThreadPoolExecutor
import requests
from hunger.paths import DATA, today
from hunger.reading.ad_facts import rights, text
from hunger.reading.demands import needs, RULES
from hunger.reading.employer import who

H = {"User-Agent": "Mozilla/5.0 (compatible; daily job page)"}
SKILLED = re.compile(
    r"\b(manager|management|supervisor|senior|lead(er|ing)?|2ic|chef|engineer|electrician|mechanic|technician|director|head|nurse|foreman|auditor|accountant|experienced|qualified|certified|specialist|marketing|developer|teacher|operator|driver|winemaker|viticulturist|agronomist|partner|administrator|carpenter|hammerhand|builder|scaffold(er|ing)?|skilled|electrical|commis|legal|accounts?|finance|caregiver|healthcare)s?\b|\btrades?(people|person)",
    re.I,
)
NOJOB = re.compile(
    r"for accommodation|accommodation for work|volunteer|expressions? of interest|\bEOI\b|\bRSE\b",
    re.I,
)  # no wage, no opening yet, or closed to the public
MAX_AGE, MAX_PAGES = 45, 130
MINIMUM = 23.95  # adult minimum wage since 1 April 2026; changes every April


def get(u):
    r = requests.get(u, headers=H, timeout=20)
    r.raise_for_status()
    return r


def posting(t):
    for m in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", t, re.S):
        try:
            d = json.loads(m, strict=False)
        except ValueError:
            continue
        for x in d if isinstance(d, list) else d.get("@graph", [d]):
            if isinstance(x, dict) and x.get("@type") == "JobPosting":
                return x


def lined(t):
    """the ad itself with its lines kept, without the site's menus and the cut-off summary"""
    b = text(re.sub(r"<!--.*?-->|<(script|style|select).*?</\1>", "", t, flags=re.S))
    b = re.sub(r"\n[ \t]+", "\n", b)
    m = re.search(r"\nJob Description\n(.*?)(?=\nKeyskills\n|\n ?Similar Jobs|$)", b, re.S)
    return m[1].strip() if m else ""


def shown(t, m):
    """seasonaljobs pages without JobPosting data: title, employer, place, experience and pay lines -> the same shape"""
    s = re.sub(
        r"\s+",
        " ",
        html.unescape(re.sub(r"<(script|style|select).*?</\1>|<[^>]+>", " ", t, flags=re.S)),
    )
    h = re.search(r"<title>\s*(.*?)\s*/\s*Seasonal Jobs", t, re.S)
    g = h and re.search(
        r"Job Details (?:--> )?"
        + re.escape(re.sub(r"\s+", " ", html.unescape(h[1])))
        + r"\s+(.{2,90}?) • (.{2,120}?) Experience (?:--> )?(.{0,60}?) Salary (?:--> )?(.{0,160}?) Posted:(.*)",
        s,
    )
    if not g:
        return None
    return {
        "@type": "JobPosting",
        "title": html.unescape(h[1]),
        "hiringOrganization": g[1],
        "jobLocation": {
            "address": {
                "addressLocality": next(
                    (
                        p.strip()
                        for p in g[2].split(",")[:-1]
                        if not re.search(r"\d|^\s*mobile", p, re.I)
                    ),
                    "",
                ),
                "addressCountry": g[2].split(",")[-1].strip(),
            }
        },
        "datePosted": m[:10],
        "experienceRequirements": g[3],
        "description": g[5],
        "lined": lined(t),
        "pay": g[4],
    }


def hourly(s):
    n = [
        float(x)
        for x in re.findall(r"\$? ?(\d\d(?:\.\d{1,2})?)(?![\d%,])", str(s or ""))
        if 23 <= float(x) <= 60
    ]
    return f"${min(n):.2f} an hour".replace(".00", "") if n else ""


def clean(s):
    return re.sub(
        r"\s+", " ", re.sub(r"[|!$*]{1,}", " ", html.unescape(html.unescape(str(s or ""))))
    ).strip(" -–,")


def place(x):
    l = x.get("jobLocation") or {}
    l = l[0] if isinstance(l, list) and l else l
    a = l.get("address") if isinstance(l, dict) else l
    if isinstance(a, str):
        p = [
            q.strip()
            for q in a.split(",")
            if q.strip() and not re.search(r"\d|new zealand", q, re.I)
        ]
        return p[-1] if p else "", "NZ" if re.search("new zealand", a, re.I) else ""
    a = a or {}
    return clean(a.get("addressLocality") or a.get("addressRegion")), str(
        a.get("addressCountry") or ""
    )


def row(x, url):
    """JobPosting -> our row, or None when it is not a paid job in New Zealand"""
    t = clean(x.get("title"))
    c, land = place(x)
    body = f"{x.get('experienceRequirements') or ''} {re.sub(r'<[^>]+>', ' ', html.unescape(x.get('description') or ''))}"
    free = bool(
        re.search(
            r"no (previous |prior )?experience (is )?(required|needed|necessary|reqd)|(full )?training (is |will be )?(provided|given)",
            body,
            re.I,
        )
    )
    org = x.get("hiringOrganization") or {}
    asks = re.search(r"\d\+? ?(years?|yrs?)", str(x.get("experienceRequirements") or ""), re.I)
    marks, q = rights(
        text(x.get("description")) + "\n" + str(x.get("experienceRequirements") or "")
    )
    if not t or NOJOB.search(t) or (land and not re.search(r"NZ|New Zealand", land, re.I)):
        return None
    return dict(
        title=t,
        employer=clean(org.get("name") if isinstance(org, dict) else org)
        or "Employer named in the ad",
        city=c,
        url=url,
        posted=str(x.get("datePosted") or "")[:10],
        until=str(x.get("validThrough") or "")[:10],
        pay=hourly(x.get("pay")),
        flags=(["skill"] if SKILLED.search(t) or (asks and not free) else ["noexp"] if free else [])
        + marks,
        who=q,
        asks=needs(x.get("lined") or text(x.get("description"))),
        us=who(
            text(x.get("description")),
            clean(org.get("name") if isinstance(org, dict) else org) or "?",
        ),
        rules=RULES,
    )


def board(sitemap, page, old, day):
    """read the sitemap, then only pages not read before or changed since"""
    L = re.findall(
        r"<loc>\s*(.*?)\s*</loc>(?:\s*<lastmod>(.*?)</lastmod>)?", get(sitemap).text, re.S
    )
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=MAX_AGE)).isoformat()
    L = sorted(
        ((u, m) for u, m in L if re.search(page, u) and m[:10] >= since),
        key=lambda l: l[1],
        reverse=True,
    )
    if not L:
        raise ValueError("sitemap has no jobs")
    out, read = {}, 0
    for u, m in L:
        k = hashlib.sha1(u.encode()).hexdigest()[:10]
        w = old.get(k)
        if w and w["mod"] == m and (not w["row"] or w["row"].get("rules") == RULES):
            out[k] = w
            continue
        if read >= MAX_PAGES:  # over the daily limit: keep what we know, read it another day
            if w and w["mod"] == m:
                out[k] = w
            continue
        read += 1
        time.sleep(0.3)
        try:
            t = get(u).text
            x = posting(t) or shown(t, m)
        except requests.RequestException:
            if w:
                out[k] = w
            continue
        out[k] = dict(mod=m, row=x and row(x, u))
    return out


def hotels(old, day):
    d = get(
        "https://api.smartrecruiters.com/v1/companies/AccorHotel/postings?country=nz&limit=100"
    ).json()["content"]
    out = {}
    for x in d:
        t = clean(x["name"])
        level = (x.get("experienceLevel") or {}).get("label")
        if NOJOB.search(t):
            continue
        was = (old.get("a" + x["id"]) or {}).get("row") or {}
        got = {k: was[k] for k in ("asks", "who", "us", "rules") if k in was}
        marks = [f for f in was.get("flags", []) if f != "skill"]
        if was.get("rules") != RULES:  # the list has no ad text: open each new ad once
            time.sleep(0.3)
            try:
                s = get(
                    "https://api.smartrecruiters.com/v1/companies/AccorHotel/postings/" + x["id"]
                ).json()["jobAd"]["sections"]
                b = {
                    k: text((s.get(k) or {}).get("text"))
                    for k in ("jobDescription", "qualifications", "additionalInformation")
                }
                marks, q = rights("\n".join(b.values()))
                got = dict(
                    asks=needs(
                        b["jobDescription"]
                        + "\nRequirements:\n"
                        + b["qualifications"]
                        + "\nAbout us:\n"
                        + b["additionalInformation"]
                    ),
                    who=q,
                    rules=RULES,
                )
            except (requests.RequestException, KeyError, ValueError):
                pass
        part = (x.get("typeOfEmployment") or {}).get("label") == "Part-time"
        out["a" + x["id"]] = dict(
            mod="",
            row=dict(
                title=t + (" (part time)" if part and "part" not in t.lower() else ""),
                employer="Accor hotels",
                city=x["location"]["city"]
                if not re.search(r"\d", x["location"]["city"])
                else "Auckland",
                url=f"https://jobs.smartrecruiters.com/AccorHotel/{x['id']}",
                posted=x["releasedDate"][:10],
                until="",
                pay="",
                flags=(
                    ["skill"]
                    if SKILLED.search(t) or level in ("Executive", "Director", "Mid-Senior Level")
                    else []
                )
                + marks,
                **got,
            ),
        )
    if not out:
        raise ValueError("no hotel jobs")
    return out


SOURCES = {
    "picknz": lambda o, d: board("https://jobs.picknz.co.nz/job-sitemap.xml", r"/job/[^/]+", o, d),
    "seasonaljobs": lambda o, d: board(
        "https://seasonaljobs.co.nz/sitemap.xml", r"co\.nz/\d+/", o, d
    ),
    "accor": hotels,
}


def main():
    f = DATA / "casual.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    day = today()

    def one(n):
        was = old.get(n, {})
        try:
            return n, dict(checked=day, error=None, pages=SOURCES[n](was.get("pages", {}), day))
        except Exception as e:
            return n, dict(
                checked=was.get("checked", ""), error=type(e).__name__, pages=was.get("pages", {})
            )

    with ThreadPoolExecutor(3) as ex:
        new = dict(ex.map(one, SOURCES))
    f.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True))
    for n, s in new.items():
        print(
            n,
            len(s["pages"]),
            "read,",
            sum(bool(p["row"]) for p in s["pages"].values()),
            "jobs",
            s["error"] or "",
        )


def open_now(day):
    f = DATA / "casual.json"
    seen, out = set(), {}
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=MAX_AGE)).isoformat()
    for n, s in (json.loads(f.read_text()) if f.exists() else {}).items():
        if (
            not s["checked"]
            or (dt.date.fromisoformat(day) - dt.date.fromisoformat(s["checked"])).days > 7
        ):
            continue
        for k, p in sorted(
            s["pages"].items(), key=lambda p: (p[1]["row"] or {}).get("posted", ""), reverse=True
        ):
            r = p["row"]
            same = r and (r["employer"].lower(), r["title"].lower(), r["city"])
            if (
                r
                and r["posted"] >= since
                and (not r["until"] or r["until"] >= day)
                and same not in seen
            ):
                seen.add(same)
                out["c:" + k] = {
                    **r,
                    "ok": s["checked"],
                    "flags": r["flags"]
                    + (["lowpay"] if r["pay"] and float(r["pay"][1:].split()[0]) < MINIMUM else []),
                }
    return out


if __name__ == "__main__":
    main()
