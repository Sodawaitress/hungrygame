"""Hunger Game on your own computer. The same page, but your likes, reasons and saved jobs go into PostgreSQL.
  python local/app.py            open http://localhost:8090   (today's page from the internet, or the last one kept)
  python local/app.py --site     use site/index.html built here instead
  local/always_on.sh install     on a Mac: open by itself when the computer starts, and again if it stops
Only this computer can reach it."""

import json, os, pathlib, sys
from contextlib import asynccontextmanager
from datetime import date, datetime
from urllib.request import urlopen
from zoneinfo import ZoneInfo
import psycopg, psycopg.sql
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from psycopg.types.json import Jsonb

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from needs import needs, heading, pieces
from extract import rights

sys.path.insert(0, str(HERE))
from papers import api
from forage import api as words_api

KEPT = ROOT / ".cache" / "page.html"
DB = os.environ.get("HUNGRY_DB", "postgresql://localhost/hungrygame")
PAGE = "https://sodawaitress.github.io/hungrygame/"
PORT = int(os.environ.get("HUNGRY_PORT", 8090))
HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}


def today():
    return datetime.now(ZoneInfo("Pacific/Auckland")).date()


def day(s):
    return date.fromisoformat(s[:10]) if s else None


def ensure():
    """make the database the first time, then the tables"""
    try:
        con = psycopg.connect(DB)
    except psycopg.OperationalError as e:
        if "does not exist" not in str(e):
            raise
        base, name = DB.rsplit("/", 1)
        with psycopg.connect(base + "/postgres", autocommit=True) as c:
            c.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
        con = psycopg.connect(DB)
    with con:
        con.execute((HERE / "schema.sql").read_text())
    con.close()


def facts(page):
    i = page.index("const D=") + 8
    return json.JSONDecoder().raw_decode(page, i)[0]


def load(page):
    """today's page -> company, job, job_tag. Run twice, nothing doubles. What left the page is marked, not deleted."""
    d = facts(page)
    now = today()
    C = d["companies"]
    J = [(c["id"], r) for c in C for r in c["roles"]]
    if len(J) < 50:
        raise ValueError(f"only {len(J)} jobs on the page, keeping what we have")
    with psycopg.connect(DB) as con, con.cursor() as q:
        q.executemany(
            """INSERT INTO company (id, name, place, scene, first_seen, last_seen) VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET name = excluded.name, place = excluded.place, scene = excluded.scene, open = true, last_seen = excluded.last_seen""",
            [(c["id"], c["name"], c.get("place") or "", c.get("scene") or "", now, now) for c in C],
        )
        q.executemany(
            """INSERT INTO job (id, company_id, title, url, city, pay, posted, closes, first_seen, last_seen) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET company_id = excluded.company_id, title = excluded.title, url = excluded.url, city = excluded.city, pay = excluded.pay,
              posted = excluded.posted, closes = excluded.closes, open = true, last_seen = excluded.last_seen""",
            [
                (
                    r["id"],
                    c,
                    r["en"],
                    r["url"],
                    ", ".join(r["where"]),
                    r.get("pay") or "",
                    day(r.get("posted")),
                    day(r.get("deadline")),
                    now,
                    now,
                )
                for c, r in J
            ],
        )
        ids = [r["id"] for _, r in J]
        q.execute("UPDATE job SET open = false WHERE open AND id <> ALL(%s)", (ids,))
        q.execute(
            "UPDATE company SET open = false WHERE open AND id <> ALL(%s)", ([c["id"] for c in C],)
        )
        q.execute("DELETE FROM job_tag WHERE job_id = ANY(%s)", (ids,))
        q.executemany(
            "INSERT INTO job_tag VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
            [
                (r["id"], k, t)
                for _, r in J
                for k, f in (("plate", "eat"), ("mark", "flags"), ("skill", "want"))
                for t in r[f]
            ],
        )
        q.execute(
            "UPDATE job SET ad_read = (id = ANY(%s)) WHERE id = ANY(%s)",
            ([r["id"] for _, r in J if "needs" in r], ids),
        )
        q.execute("DELETE FROM job_need WHERE job_id = ANY(%s)", (ids,))
        q.executemany(
            "INSERT INTO job_need VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
            [
                (
                    n["id"],
                    r["id"],
                    n["what"],
                    n.get("quote") or n["what"],
                    n["must"],
                    k == "licence",
                    n.get("group") or "",
                )
                for _, r in J
                for k in ("needs", "licence")
                for n in r.get(k) or []
            ],
        )
    return len(C), len(J)


def read():
    """tables -> the shape the page uses; None when nothing was ever saved here"""
    with psycopg.connect(DB) as con:
        g = lambda s: con.execute(s).fetchall()
        ch = g("SELECT company_id, verdict FROM choice ORDER BY at, company_id")
        why = {}
        for c, r in g("SELECT company_id, reason FROM choice_reason ORDER BY at, reason"):
            why.setdefault(c, []).append(r)
        eat = {j: [] for (j,) in g("SELECT job_id FROM my_plate_none")}
        built = {}
        for j, p in g("SELECT job_id, plate FROM my_plate ORDER BY job_id, plate"):
            eat.setdefault(j, []).append(p)
        for p, n in g("SELECT project, step FROM project_step ORDER BY project, step"):
            built.setdefault(p, []).append(n)
        s = dict(
            have=[x for (x,) in g("SELECT skill FROM have_skill ORDER BY at, skill")],
            heart=[c for c, v in ch if v == "like"],
            **{"pass": [c for c, v in ch if v == "pass"]},
            why=why,
            eat=eat,
            built=built,
            track={
                j: dict(
                    t=t,
                    co=co,
                    url=u,
                    stage=st,
                    at=a.isoformat(),
                    since=si.isoformat(),
                    then=th,
                    **({"super": True} if su else {}),
                )
                for j, t, co, u, st, a, si, th, su in g(
                    "SELECT job_id, title, company, url, stage, saved, since, then_job, super FROM tracked_job ORDER BY saved, job_id"
                )
            },
        )
        s["plan"] = {
            w.isoformat(): dict(days=ds, place=pl, jobs=js)
            for w, ds, pl, js in g(
                "SELECT week, days, place, array(SELECT job_id FROM week_job j WHERE j.week = p.week ORDER BY job_id) FROM week_plan p ORDER BY week"
            )
        }
        J = lambda t: g(f"SELECT {t}")
        raw, ans = {}, {}
        for i, q_, a in J(
            "experience_id, question, answer FROM experience_answer ORDER BY experience_id, step"
        ):
            raw.setdefault(i, []).append(dict(q=q_, a=a))
        for i, n in J("experience_id, need_id FROM experience_need ORDER BY experience_id, pos"):
            ans.setdefault(i, []).append(n)
        s["cards"] = {
            i: dict(
                group=t,
                did=d,
                how=h,
                result=r,
                needs=ans.get(i, []),
                raw=raw.get(i, []),
                at=a.isoformat(),
            )
            for i, t, d, h, r, a in J("id, topic, did, how, result, at FROM experience ORDER BY id")
        }
        s["asks"] = {
            t: dict(s=st, at=a.isoformat(), n=n)
            for t, st, a, n in J("topic, state, at, companies FROM no_answer ORDER BY topic")
        }
        s["mine"] = {}
        s["hits"] = {}
        for i, j, w, q_, m, t in J(
            "id, job_id, what, quote, must, topic FROM my_need ORDER BY job_id, pos"
        ):
            s["mine"].setdefault(j, []).append(dict(id=i, what=w, quote=q_, must=m, group=t))
        s["drafts"] = {
            f"{j}|{n}": dict(b, at=a.isoformat())
            for j, n, b, a in J("job_id, need_id, body, at FROM draft ORDER BY job_id, need_id")
        }
        for j, d in J("job_id, day FROM work_day ORDER BY job_id, day"):
            s["hits"].setdefault(j, []).append(d.isoformat())
        s["later"] = {
            c: a.isoformat() for c, a in J("company_id, at FROM put_aside ORDER BY company_id")
        }
        s["train"] = next((d.isoformat() for (d,) in J("started FROM training")), "")
        used = (
            any(s.values())
            or con.execute("SELECT EXISTS (SELECT 1 FROM choice_event)").fetchone()[0]
        )
    return s if used else None


def write(s):
    """the page's whole state -> tables, all or nothing. Rows that did not change keep their time."""
    like, no = set(s["heart"]), set(s["pass"]) - set(s["heart"])
    picked = like | no
    now = today()
    with psycopg.connect(DB) as con, con.cursor() as q:
        q.execute("SELECT pg_advisory_xact_lock(8090)")  # two open tabs take turns
        q.executemany(
            "INSERT INTO company (id, name, open, first_seen, last_seen) VALUES (%s, %s, false, %s, %s) ON CONFLICT DO NOTHING",
            [(c, c, now, now) for c in picked],
        )
        q.execute("DELETE FROM choice WHERE company_id <> ALL(%s)", (list(picked),))
        q.executemany(
            """INSERT INTO choice (company_id, verdict) VALUES (%s, %s)
            ON CONFLICT (company_id) DO UPDATE SET verdict = excluded.verdict, at = now() WHERE choice.verdict <> excluded.verdict""",
            [(c, "like" if c in like else "pass") for c in picked],
        )
        why = [(c, r) for c, rs in s["why"].items() if c in picked for r in rs]
        q.execute(
            "DELETE FROM choice_reason r WHERE NOT EXISTS (SELECT 1 FROM unnest(%s::text[], %s::text[]) n(c, w) WHERE n.c = r.company_id AND n.w = r.reason)",
            ([c for c, _ in why], [w for _, w in why]),
        )
        q.executemany(
            "INSERT INTO choice_reason (company_id, reason) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            why,
        )
        q.execute("DELETE FROM have_skill WHERE skill <> ALL(%s)", (s["have"],))
        q.executemany(
            "INSERT INTO have_skill (skill) VALUES (%s) ON CONFLICT DO NOTHING",
            [(x,) for x in s["have"]],
        )
        q.execute("DELETE FROM tracked_job WHERE job_id <> ALL(%s)", (list(s["track"]),))
        q.executemany(
            """INSERT INTO tracked_job (job_id, title, company, url, stage, saved, since, then_job, super) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (job_id) DO UPDATE SET stage = excluded.stage, since = excluded.since, then_job = excluded.then_job, super = excluded.super""",
            [
                (
                    j,
                    t["t"],
                    t["co"],
                    t["url"],
                    t["stage"],
                    day(t["at"]),
                    day(t["since"]),
                    t.get("then") or "",
                    bool(t.get("super")),
                )
                for j, t in s["track"].items()
            ],
        )
        if "plan" in s:  # a page from before the weekly plan sends none; keep what is here
            q.execute("DELETE FROM week_plan")
            q.executemany(
                "INSERT INTO week_plan VALUES (%s, %s, %s)",
                [(day(w), p["days"], p["place"]) for w, p in s["plan"].items()],
            )
            q.executemany(
                "INSERT INTO week_job VALUES (%s, %s) ON CONFLICT DO NOTHING",
                [(day(w), j) for w, p in s["plan"].items() for j in p["jobs"]],
            )
        if all(
            isinstance(s.get(k), dict) for k in ("cards", "asks", "mine", "drafts", "hits")
        ):  # an older page sends none of these; keep what is here
            for t in ("experience", "no_answer", "my_need", "draft", "work_day", "training"):
                q.execute(f"DELETE FROM {t}")
            C = s["cards"].items()
            q.executemany(
                "INSERT INTO experience VALUES (%s, %s, %s, %s, %s, %s)",
                [(i, c["group"], c["did"], c["how"], c["result"], day(c["at"])) for i, c in C],
            )
            q.executemany(
                "INSERT INTO experience_answer VALUES (%s, %s, %s, %s)",
                [(i, n, r["q"], r["a"]) for i, c in C for n, r in enumerate(c["raw"])],
            )
            q.executemany(
                "INSERT INTO experience_need VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                [(i, x, n) for i, c in C for n, x in enumerate(c["needs"])],
            )
            q.executemany(
                "INSERT INTO no_answer VALUES (%s, %s, %s, %s)",
                [(t, a["s"], day(a["at"]), a["n"]) for t, a in s["asks"].items()],
            )
            q.executemany(
                "INSERT INTO my_need VALUES (%s, %s, %s, %s, %s, %s, %s)",
                [
                    (n["id"], j, i, n["what"], n["quote"], n["must"], n["group"])
                    for j, ns in s["mine"].items()
                    for i, n in enumerate(ns)
                ],
            )
            q.executemany(
                "INSERT INTO draft VALUES (%s, %s, %s, %s)",
                [
                    (
                        *k.rsplit("|", 1),
                        Jsonb({a: b for a, b in d.items() if a != "at"}),
                        day(d["at"]),
                    )
                    for k, d in s["drafts"].items()
                ],
            )
            q.executemany(
                "INSERT INTO work_day VALUES (%s, %s) ON CONFLICT DO NOTHING",
                [(j, day(d)) for j, ds in s["hits"].items() for d in ds],
            )
            if isinstance(s.get("later"), dict):
                q.execute("DELETE FROM put_aside")
                q.executemany(
                    "INSERT INTO put_aside VALUES (%s, %s)",
                    [(c, day(a)) for c, a in s["later"].items()],
                )
            if s.get("train"):
                q.execute("INSERT INTO training (started) VALUES (%s)", (day(s["train"]),))
        q.execute("DELETE FROM my_plate")
        q.execute("DELETE FROM my_plate_none")
        q.execute("DELETE FROM project_step")
        q.executemany(
            "INSERT INTO my_plate VALUES (%s, %s) ON CONFLICT DO NOTHING",
            [(j, p) for j, ps in s["eat"].items() for p in ps],
        )
        q.executemany(
            "INSERT INTO my_plate_none VALUES (%s)", [(j,) for j, ps in s["eat"].items() if not ps]
        )
        q.executemany(
            "INSERT INTO project_step VALUES (%s, %s) ON CONFLICT DO NOTHING",
            [(p, n) for p, ns in s["built"].items() for n in ns],
        )


SHAPE = {
    "have": list,
    "heart": list,
    "pass": list,
    "why": dict,
    "track": dict,
    "eat": dict,
    "built": dict,
}


def page(site=False):
    if site:
        return (ROOT / "site" / "index.html").read_text()
    try:
        t = urlopen(PAGE, timeout=20).read().decode()
        n = sum(len(c["roles"]) for c in facts(t)["companies"])
        if n < 50:
            raise ValueError(f"only {n} jobs")  # a broken page never replaces a good one
        KEPT.parent.mkdir(exist_ok=True)
        new = KEPT.with_suffix(".new")
        new.write_text(t)
        new.replace(KEPT)
        return t
    except (OSError, ValueError) as e:
        if not KEPT.exists():
            raise
        print("no fresh page, using the last one:", type(e).__name__)
        return KEPT.read_text()


now_showing = {"day": None, "html": ""}


def current():
    if now_showing["day"] != datetime.now().strftime("%F %H"):  # look for a newer page once an hour
        t = page("--site" in sys.argv)
        print("%d companies, %d jobs in the database" % load(t))
        now_showing.update(day=datetime.now().strftime("%F %H"), html=t)
    return now_showing["html"]


@asynccontextmanager
async def start(_):
    ensure()
    current()
    yield


app = FastAPI(lifespan=start, docs_url=None, redoc_url=None)
app.include_router(api)
app.include_router(words_api)


@app.middleware("http")
async def only_here(r: Request, go):
    o = r.headers.get("origin")
    if r.headers.get("host") not in HOSTS or (o and o.split("//")[-1] not in HOSTS):
        return HTMLResponse("This page only answers its own computer.", 403)
    return await go(r)


@app.get("/", response_class=HTMLResponse)
def home():
    s = json.dumps(read(), ensure_ascii=False).replace("<", "\\u003c")
    return HTMLResponse(
        current().replace("<script>", f"<script>window.HG={s}</script>\n<script>", 1),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/{pic}.png")
def picture(pic: str):
    f = ROOT / "projects" / (pathlib.Path(pic).name + ".png")
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


def change(cur, p):
    """apply only what one page changed, so a page that has been open for hours cannot undo newer work"""
    for k, c in p.items():
        if k not in EMPTY or not isinstance(c, dict):
            raise HTTPException(400, "not a change")
        if isinstance(EMPTY[k], list):
            cur[k] = list(dict.fromkeys([x for x in cur[k] if x not in c["del"]] + c["add"]))
            o = {"heart": "pass", "pass": "heart"}.get(k)
            if o:
                cur[o] = [x for x in cur[o] if x not in c["add"]]
        elif isinstance(EMPTY[k], dict):
            cur[k] = {a: b for a, b in cur[k].items() if a not in c["del"]} | c["set"]
        else:
            cur[k] = c["val"]
    return cur


EMPTY = {
    "have": [],
    "heart": [],
    "pass": [],
    "why": {},
    "track": {},
    "eat": {},
    "built": {},
    "plan": {},
    "cards": {},
    "asks": {},
    "mine": {},
    "drafts": {},
    "hits": {},
    "later": {},
    "train": "",
}


def merge(p):
    with psycopg.connect(DB) as con:
        con.execute("SELECT pg_advisory_xact_lock(8091)")
        write(change({**EMPTY, **(read() or {})}, p))  # read, change, write: one page at a time


@app.patch("/api/state")
def save_change(p: dict):
    try:
        merge(p)
    except (KeyError, TypeError, AttributeError) as e:
        raise HTTPException(400, "not a change") from e
    return {"ok": True}


@app.put("/api/state")
def save(s: dict):
    """a page from before changes were sent alone: take in what it has, remove nothing"""
    if any(not isinstance(s.get(k), t) for k, t in SHAPE.items()) or not isinstance(
        s.get("plan", {}), dict
    ):
        raise HTTPException(400, "not the page's state")
    merge(
        {
            k: {"add": s[k], "del": []}
            if isinstance(EMPTY[k], list)
            else {"set": s[k], "del": []}
            if isinstance(EMPTY[k], dict)
            else {"val": s[k]}
            for k in EMPTY
            if s.get(k)
        }
    )
    return {"ok": True}


def sort_out(t):
    """an ad you pasted -> what it asks for, by the same rules as the daily reading. Nothing leaves this computer"""
    plain = not any(heading(l) == "must" for l in pieces(t))
    r = needs("Requirements:\n" + t if plain and len(t) < 2500 else t) or dict(needs=[], licence=[])
    who = rights(t)[1]
    row = lambda n, g: dict(
        what=n["what"], quote=n.get("quote") or n["what"], must=n["must"], group=g
    )
    return (
        [row(n, n["group"]) for n in r["needs"]]
        + [row(n, "paper") for n in r["licence"]]
        + ([dict(what=who[:120], quote=who, must=True, group="paper")] if who else [])
    )


@app.post("/api/read")
def read_ad(b: dict):
    if not isinstance(b.get("text"), str) or len(b["text"]) > 20000:
        raise HTTPException(400, "send the ad's text")
    return sort_out(b["text"])


@app.get("/api/reasons")
def reasons():
    with psycopg.connect(DB) as c:
        return [
            dict(about=a, what=w, liked=l, passed=p, companies=n)
            for a, w, l, p, n in c.execute(
                "SELECT * FROM reasons_so_far ORDER BY liked + passed DESC, what"
            )
        ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
