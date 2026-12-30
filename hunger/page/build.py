"""data/*.json + content.py -> site/index.html. Ads Llama has not written yet still appear, built from facts alone."""

import hashlib, json, re, shutil, datetime as dt
from hunger.page.companies import HAVE, KIND, COMPANIES, BARE, INZ_CHECKED
from hunger.paths import DATA, ADS, ROOT, today
from hunger.writing.job_lines import sig
from hunger.reading.ad_facts import TAGS, facts
from hunger.sources.scouted_links import SKIP, REPOST
from hunger.page.project_guide import PROJECTS
from hunger.page.plates import guess, LOW
from hunger.sources.job_moves import read, replay
from hunger.sources.casual_work import open_now
from hunger.reading.demands import needs, named
from hunger.reading.employer import who
from hunger.page.webpage import join_page

HOSTED = re.compile(
    r"smartrecruiters|ashbyhq|applynow|qjumpers|staffcv|careercentre|icims|jobs\.govt\.nz|myworkday|lever\.co|greenhouse",
    re.I,
)
assert set(TAGS) <= set(HAVE)
state = json.loads((DATA / "openings.json").read_text())
market = json.loads((DATA / "market.json").read_text())
day = today()


def saved(n, p=DATA):
    return json.loads((p / n).read_text()) if (p / n).exists() else {}


ads, words = saved(ADS.name, ADS.parent), saved("copy.json")
was = saved("written.json")
written = {}
read_before = saved("asks.json")
asks = {}


def lines(i):
    a = ads.get(i)
    w = (
        words.get(sig(a["title"], a["body"])) if a else was.get(i)
    )  # a feed that failed today keeps yesterday's lines
    if not w or "do" not in w:
        return {}
    written[i] = {k: w[k] for k in ("hook", "do", "need")}
    return written[i]


def wants(i, got, skilled=False):
    """what this ad asks for; nothing when it was not read, empty lists when it was read and says nothing"""
    if got is None:
        return {}
    w = named(i, got)
    empty = not w["needs"] and not w["licence"]
    return (
        {} if empty and (skilled or got["needs"] or got["licence"]) else w
    )  # never "asks nothing" when something says otherwise


def from_feed(i):
    a = ads.get(i)
    got = (
        needs(a["body"]) if a else read_before.get(i)
    )  # a feed that failed today keeps what was read
    if got is not None:
        asks[i] = got
    return wants(i, got)


def site_role(c, k, j, extra):
    return {
        **dict(
            id=f"{c}:{k}",
            en=j["title"],
            url=j["url"],
            posted=j["posted"],
            seen=j["seen"],
            pay=j["pay"],
            deadline=j["deadline"],
            flags=j["flags"],
            who=j.get("who"),
            level=j["level"],
            cat=j["kind"],
            where=j["places"],
            want=j["tags"],
            auto=True,
        ),
        **lines(f"{c}:{k}"),
        **from_feed(f"{c}:{k}"),
        **extra,
    }


out, legacy, closed = [], {}, {}
copy = {c["id"]: c for c in COMPANIES} | {
    k: dict(id=k, name=n, site=s, src=s, scene="chart", about=[], people=[], roles=[])
    for k, (n, s) in BARE.items()
}
for cid, c in copy.items():
    s = state.get(cid)
    if not s or "jobs" not in s:
        print("no data yet:", cid)
        continue
    closed |= {f"{cid}:{k}": v["on"] for k, v in s["closed"].items()}
    jobs, used, roles = s["jobs"], set(), []

    def find(m):
        return next((k for k, j in jobs.items() if j["title"] == m), None) or next(
            (k for k, j in jobs.items() if j["title"].startswith(m)), None
        )

    for i, r in enumerate(c["roles"]):
        assert set(r["want"]) <= set(HAVE) and set(r["kind"]) <= set(KIND), r["match"]
        k = find(r["match"])
        if not k:
            print("closed, copy unused:", c["name"], r["match"])
            continue
        used.add(k)
        legacy[f"{cid}-{i}"] = f"{cid}:{k}"
        ups = [jobs[u] for u in map(find, r["up"]) if u]
        roles.append(
            site_role(
                cid,
                k,
                jobs[k],
                {
                    **{a: b for a, b in r.items() if a != "match"},
                    "auto": False,
                    "up": [dict(t=u["title"], url=u["url"]) for u in ups],
                },
            )
        )
    roles += [site_role(cid, k, j, {}) for k, j in jobs.items() if k not in used]
    if not roles:
        print("nothing open:", cid)
        continue
    n = len({j["title"] for j in jobs.values()})
    towns = sorted(
        {
            t
            for j in jobs.values()
            for t in ("Auckland", "Wellington", "Christchurch")
            if any(t in p for p in j["places"])
        }
    )
    out.append(
        {
            **c,
            "roles": roles,
            "open": n,
            "place": c.get("place") or ", ".join(towns) or "New Zealand",
            "hook": c.get("hook") or f"{n} kinds of jobs open in New Zealand",
            "line": c.get("line") or "",
            "us": next(
                filter(
                    None,
                    (who(ads[i]["body"], c["name"]) for i in (r["id"] for r in roles) if i in ads),
                ),
                "",
            ),
            "checked": s["checked"],
            "failed": bool(s.get("error")),
        }
    )
# employers seen by the daily scout; ads that look closed are held back at once and called closed when a second day agrees
SAY = {
    k: dict(line=v["line"], url=v["url"]) for k, v in saved("voice.json").items() if v.get("line")
}  # one line in the employer's own words
scout, links = saved("scout.json"), saved("links.json")
have = {c["name"].lower() for c in out}
group = {}
SCENE = [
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
ALIAS = {
    "MPI": "Ministry for Primary Industries",
    "MSD": "Ministry of Social Development",
    "Auckland International Airport": "Auckland Airport",
    "Auckland War Memorial Museum": "Auckland Museum",
    "Aratoi Wairarapa Museum of Art and History": "Aratoi Wairarapa Museum",
}
for k, r in scout.items():
    r["employer"] = ALIAS.get(r["employer"], r["employer"])
    l = links.get(k, {})
    kid = "s:" + k
    if l.get("gone"):
        closed[kid] = l["gone"]
        continue
    if (
        l.get("miss")
        or (r["closes"] and r["closes"] < day)
        or any(r["employer"].lower().startswith(h) for h in have)
    ):
        continue
    old = (dt.date.fromisoformat(day) - dt.date.fromisoformat(max(r["seen"], l.get("ok", "")))).days
    if old > 21 and not r["closes"]:
        continue
    f = facts(r["title"], "")
    own = not (SKIP.search(r["url"]) or REPOST.search(r["url"]) or HOSTED.search(r["url"]))
    pay = re.search(r"\s*\(([^()]*\$[^()]*)\)", r["title"])
    t = r["title"].replace(pay[0], "") if pay else r["title"]
    group.setdefault(r["employer"], []).append(
        dict(
            id=kid,
            en=t,
            url=r["url"],
            posted="",
            seen=r["first"],
            pay=pay and pay[1],
            deadline=r["closes"],
            closes=r["closes"],
            flags=[],
            level=f["level"],
            cat="",
            where=[r["city"]] if r["city"] else [],
            want=[],
            auto=True,
            eye="" if l.get("ok") else r["seen"],
            own=own,
            last=max(r["seen"], l.get("ok", "")),
            us=l.get("us") or "",
            **wants(kid, l.get("asks")),
        )
    )
for k, r in open_now(day).items():
    group.setdefault(r["employer"], []).append(
        dict(
            id=k,
            en=r["title"],
            url=r["url"],
            posted=r["posted"],
            seen="",
            pay=r["pay"],
            deadline="",
            closes="",
            flags=r["flags"],
            who=r.get("who"),
            level="",
            cat="",
            where=[r["city"]] if r["city"] else [],
            want=[],
            auto=True,
            eye="",
            own=False,
            last=r["ok"],
            easy=True,
            us=r.get("us") or "",
            **wants(k, r.get("asks"), "skill" in r["flags"]),
        )
    )
for k, r in saved("odd.json").get("rows", {}).items():
    if r["closes"] and r["closes"] < day:
        continue
    group.setdefault(r["employer"], []).append(
        dict(
            id="o:" + k,
            en=r["title"],
            url=r["url"],
            posted="",
            seen=r["first"],
            pay=r["pay"],
            deadline=r["closes"],
            closes=r["closes"],
            flags=r["flags"],
            level="",
            cat="",
            where=[r["city"]] if r["city"] else [],
            want=[],
            auto=True,
            eye="" if r["ok"] == day else r["ok"],
            own=False,
            last=r["ok"],
            odd=True,
            **({"do": r["do"], "need": r["need"]} if "do" in r else {}),
        )
    )
for e, rs in sorted(group.items(), key=lambda g: max(r["last"] for r in g[1]), reverse=True):
    rs.sort(key=lambda r: r["last"], reverse=True)
    words = " ".join(r["en"] for r in rs).lower()
    site = next(("/".join(r["url"].split("/")[:3]) + "/" for r in rs if r["own"]), "")
    ok = [links.get(r["id"][2:], {}).get("ok") or r["last"] for r in rs if not r["eye"]]
    us = next(filter(None, [r.pop("us", "") for r in rs]), "")
    out.append(
        dict(
            id="e-" + hashlib.sha1(e.lower().encode()).hexdigest()[:8],
            name=e,
            place=", ".join(dict.fromkeys(w for r in rs for w in r["where"])),
            scene=next((s for s, p in SCENE if re.search(p, words + " " + e.lower())), "town"),
            hook=rs[0]["en"],
            line="",
            us=us,
            about=[],
            people=[],
            site=site,
            scout=True,
            open=len(rs),
            checked=max(ok or [rs[0]["last"]]),
            failed=False,
            roles=rs,
        )
    )
again = {m["id"] for m in replay(read()).values() if m["what"] == "again"}
SAY |= {ALIAS[k]: v for k, v in SAY.items() if k in ALIAS}
for c in out:
    c["say"] = SAY.get(c["id"]) or SAY.get(c["name"])
    for r in c["roles"]:
        r["again"] = r["id"] in again
        r["eat"] = (
            ["champignon"]
            if r.pop("odd", 0)
            else list(
                dict.fromkeys(
                    (["chips"] if r.pop("easy", 0) else [])
                    + guess(
                        r["en"], r.get("pay") or "", r["flags"], bool(c.get("inz")), not r["auto"]
                    )
                )
            )
        )
count = {
    k: sum(k in r["eat"] for c in out for r in c["roles"])
    for k in ("chips", "chicken", "cake", "champignon")
}
days = [
    l
    for l in (
        (DATA / "menu.jsonl").read_text().splitlines() if (DATA / "menu.jsonl").exists() else []
    )
    if json.loads(l)["day"] != day
]
(DATA / "menu.jsonl").write_text("\n".join(days + [json.dumps(dict(day=day, **count))]) + "\n")
data = dict(
    day=day,
    have=HAVE,
    kind=KIND,
    companies=out,
    legacy=legacy,
    closed=closed,
    market=market,
    inz=INZ_CHECKED,
    projects=PROJECTS,
    low=[k for k in count if k != "champignon" and count[k] < LOW],
)
(ROOT / "site").mkdir(exist_ok=True)
[shutil.copy(ROOT / "projects" / p["pic"], ROOT / "site" / p["pic"]) for p in PROJECTS]
tmp = ROOT / "site/index.tmp"
tmp.write_text(join_page(data))
tmp.replace(ROOT / "site/index.html")
(DATA / "asks.json").write_text(json.dumps(asks, ensure_ascii=False, indent=1, sort_keys=True))
(DATA / "written.json").write_text(
    json.dumps(written, ensure_ascii=False, indent=1, sort_keys=True)
)
print(
    len(out),
    "companies,",
    sum(len(c["roles"]) for c in out),
    "roles,",
    len(written),
    "written,",
    sum("needs" in r for c in out for r in c["roles"]),
    "with what they ask for",
)
