"""My own copy's memory: the jobs of the day and everything I did with them, in PostgreSQL.
The page holds one object (`state`); here each part of it has its own tables, one function to read and one to write."""

import os
import pathlib
from datetime import date, datetime
from zoneinfo import ZoneInfo

import psycopg
import psycopg.sql
from psycopg.types.json import Jsonb

from hunger.page.webpage import read_data

DATABASE = os.environ.get("HUNGRY_DB", "postgresql://localhost/hungrygame")
SCHEMA = pathlib.Path(__file__).parent / "schema.sql"
FEWEST_JOBS = 50  # a page with fewer is broken


def today():
    return datetime.now(ZoneInfo("Pacific/Auckland")).date()


def as_date(text):
    return date.fromisoformat(text[:10]) if text else None


def make_database():
    """make the database the first time, then the tables"""
    try:
        db = psycopg.connect(DATABASE)
    except psycopg.OperationalError as error:
        if "does not exist" not in str(error):
            raise
        base, name = DATABASE.rsplit("/", 1)
        with psycopg.connect(base + "/postgres", autocommit=True) as server:
            server.execute(
                psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name))
            )
        db = psycopg.connect(DATABASE)
    with db:
        db.execute(SCHEMA.read_text())
    db.close()


def save_jobs(page):
    """today's page -> company, job, job_tag, job_need. Run twice, nothing doubles. What left the page is marked, not deleted."""
    companies = read_data(page)["companies"]
    jobs = [(company["id"], job) for company in companies for job in company["roles"]]
    if len(jobs) < FEWEST_JOBS:
        raise ValueError(f"only {len(jobs)} jobs on the page, keeping what we have")
    with psycopg.connect(DATABASE) as con, con.cursor() as db:
        save_open_companies(db, companies)
        save_open_jobs(db, jobs)
        save_tags(db, jobs)
        save_needs(db, jobs)
    return len(companies), len(jobs)


def save_open_companies(db, companies):
    now = today()
    db.executemany(
        """INSERT INTO company (id, name, place, scene, first_seen, last_seen) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (id) DO UPDATE SET name = excluded.name, place = excluded.place, scene = excluded.scene, open = true, last_seen = excluded.last_seen""",
        [
            (c["id"], c["name"], c.get("place") or "", c.get("scene") or "", now, now)
            for c in companies
        ],
    )
    db.execute(
        "UPDATE company SET open = false WHERE open AND id <> ALL(%s)",
        ([c["id"] for c in companies],),
    )


def save_open_jobs(db, jobs):
    now = today()
    db.executemany(
        """INSERT INTO job (id, company_id, title, url, city, pay, posted, closes, first_seen, last_seen) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (id) DO UPDATE SET company_id = excluded.company_id, title = excluded.title, url = excluded.url, city = excluded.city, pay = excluded.pay,
          posted = excluded.posted, closes = excluded.closes, open = true, last_seen = excluded.last_seen""",
        [
            (
                job["id"],
                company_id,
                job["en"],
                job["url"],
                ", ".join(job["where"]),
                job.get("pay") or "",
                as_date(job.get("posted")),
                as_date(job.get("deadline")),
                now,
                now,
            )
            for company_id, job in jobs
        ],
    )
    ids = [job["id"] for _, job in jobs]
    read = [job["id"] for _, job in jobs if "needs" in job]
    db.execute("UPDATE job SET open = false WHERE open AND id <> ALL(%s)", (ids,))
    db.execute("UPDATE job SET ad_read = (id = ANY(%s)) WHERE id = ANY(%s)", (read, ids))


def save_tags(db, jobs):
    db.execute("DELETE FROM job_tag WHERE job_id = ANY(%s)", ([job["id"] for _, job in jobs],))
    db.executemany(
        "INSERT INTO job_tag VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        [
            (job["id"], kind, tag)
            for _, job in jobs
            for kind, field in (("plate", "eat"), ("mark", "flags"), ("skill", "want"))
            for tag in job[field]
        ],
    )


def save_needs(db, jobs):
    db.execute("DELETE FROM job_need WHERE job_id = ANY(%s)", ([job["id"] for _, job in jobs],))
    db.executemany(
        "INSERT INTO job_need VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
        [
            (
                need["id"],
                job["id"],
                need["what"],
                need.get("quote") or need["what"],
                need["must"],
                kind == "licence",
                need.get("group") or "",
            )
            for _, job in jobs
            for kind in ("needs", "licence")
            for need in job.get(kind) or []
        ],
    )


# ---- tables -> the page's state. `rows` runs one question and gives back all its rows
def grouped(pairs):
    """[(a, 1), (a, 2), (b, 3)] -> {a: [1, 2], b: [3]}"""
    out = {}
    for key, value in pairs:
        out.setdefault(key, []).append(value)
    return out


def read_choices(rows):
    choices = rows("SELECT company_id, verdict FROM choice ORDER BY at, company_id")
    reasons = rows("SELECT company_id, reason FROM choice_reason ORDER BY at, reason")
    aside = rows("SELECT company_id, at FROM put_aside ORDER BY company_id")
    skills = rows("SELECT skill FROM have_skill ORDER BY at, skill")
    return {
        "have": [skill for (skill,) in skills],
        "heart": [company for company, verdict in choices if verdict == "like"],
        "pass": [company for company, verdict in choices if verdict == "pass"],
        "why": grouped(reasons),
        "later": {company: at.isoformat() for company, at in aside},
    }


def read_tracked(rows):
    found = rows(
        "SELECT job_id, title, company, url, stage, saved, since, then_job, super FROM tracked_job ORDER BY saved, job_id"
    )
    work_days = rows("SELECT job_id, day FROM work_day ORDER BY job_id, day")
    return {
        "track": {
            job_id: dict(
                t=title,
                co=company,
                url=url,
                stage=stage,
                at=saved.isoformat(),
                since=since.isoformat(),
                then=then_job,
                **({"super": True} if super_like else {}),
            )
            for job_id, title, company, url, stage, saved, since, then_job, super_like in found
        },
        "hits": grouped((job_id, day.isoformat()) for job_id, day in work_days),
    }


def read_plates_and_projects(rows):
    # a job I took off every plate is still an answer: an empty list
    plates = {job_id: [] for (job_id,) in rows("SELECT job_id FROM my_plate_none")}
    chosen = rows("SELECT job_id, plate FROM my_plate ORDER BY job_id, plate")
    steps = rows("SELECT project, step FROM project_step ORDER BY project, step")
    return {"eat": {**plates, **grouped(chosen)}, "built": grouped(steps)}


def read_plan(rows):
    weeks = rows(
        "SELECT week, days, place, array(SELECT job_id FROM week_job j WHERE j.week = p.week ORDER BY job_id) FROM week_plan p ORDER BY week"
    )
    started = rows("SELECT started FROM training")
    return {
        "plan": {
            week.isoformat(): dict(days=days, place=place, jobs=jobs)
            for week, days, place, jobs in weeks
        },
        "train": started[0][0].isoformat() if started else "",
    }


def read_scars(rows):
    """what I have done, and what I have not"""
    answers = grouped(
        (scar, dict(q=question, a=answer))
        for scar, question, answer in rows(
            "SELECT experience_id, question, answer FROM experience_answer ORDER BY experience_id, step"
        )
    )
    needs = grouped(
        rows("SELECT experience_id, need_id FROM experience_need ORDER BY experience_id, pos")
    )
    scars = rows("SELECT id, topic, did, how, result, at FROM experience ORDER BY id")
    no_answer = rows("SELECT topic, state, at, companies FROM no_answer ORDER BY topic")
    return {
        "cards": {
            scar: dict(
                group=topic,
                did=did,
                how=how,
                result=result,
                needs=needs.get(scar, []),
                raw=answers.get(scar, []),
                at=at.isoformat(),
            )
            for scar, topic, did, how, result, at in scars
        },
        "asks": {
            topic: dict(s=state, at=at.isoformat(), n=companies)
            for topic, state, at, companies in no_answer
        },
    }


def read_writing(rows):
    my_needs = rows("SELECT id, job_id, what, quote, must, topic FROM my_need ORDER BY job_id, pos")
    drafts = rows("SELECT job_id, need_id, body, at FROM draft ORDER BY job_id, need_id")
    return {
        "mine": grouped(
            (job_id, dict(id=need_id, what=what, quote=quote, must=must, group=topic))
            for need_id, job_id, what, quote, must, topic in my_needs
        ),
        "drafts": {
            f"{job_id}|{need_id}": dict(body, at=at.isoformat())
            for job_id, need_id, body, at in drafts
        },
    }


READERS = (
    read_choices,
    read_tracked,
    read_plates_and_projects,
    read_plan,
    read_scars,
    read_writing,
)


def read_state():
    """tables -> the shape the page uses; None when nothing was ever saved here"""
    with psycopg.connect(DATABASE) as db:

        def rows(question):
            return db.execute(question).fetchall()

        state = {}
        for read in READERS:
            state.update(read(rows))
        used = any(state.values()) or rows("SELECT EXISTS (SELECT 1 FROM choice_event)")[0][0]
    return state if used else None


# ---- the page's state -> tables
def write_choices(db, state):
    liked = set(state["heart"])
    passed = set(state["pass"]) - liked
    chosen, now = liked | passed, today()
    db.executemany(
        "INSERT INTO company (id, name, open, first_seen, last_seen) VALUES (%s, %s, false, %s, %s) ON CONFLICT DO NOTHING",
        [(company, company, now, now) for company in chosen],
    )
    db.execute("DELETE FROM choice WHERE company_id <> ALL(%s)", (list(chosen),))
    db.executemany(
        """INSERT INTO choice (company_id, verdict) VALUES (%s, %s)
        ON CONFLICT (company_id) DO UPDATE SET verdict = excluded.verdict, at = now() WHERE choice.verdict <> excluded.verdict""",
        [(company, "like" if company in liked else "pass") for company in chosen],
    )
    reasons = [
        (company, reason)
        for company, given in state["why"].items()
        if company in chosen
        for reason in given
    ]
    db.execute(
        "DELETE FROM choice_reason r WHERE NOT EXISTS (SELECT 1 FROM unnest(%s::text[], %s::text[]) n(c, w) WHERE n.c = r.company_id AND n.w = r.reason)",
        ([company for company, _ in reasons], [reason for _, reason in reasons]),
    )
    db.executemany(
        "INSERT INTO choice_reason (company_id, reason) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        reasons,
    )
    db.execute("DELETE FROM have_skill WHERE skill <> ALL(%s)", (state["have"],))
    db.executemany(
        "INSERT INTO have_skill (skill) VALUES (%s) ON CONFLICT DO NOTHING",
        [(skill,) for skill in state["have"]],
    )


def write_tracked(db, state):
    db.execute("DELETE FROM tracked_job WHERE job_id <> ALL(%s)", (list(state["track"]),))
    db.executemany(
        """INSERT INTO tracked_job (job_id, title, company, url, stage, saved, since, then_job, super) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (job_id) DO UPDATE SET stage = excluded.stage, since = excluded.since, then_job = excluded.then_job, super = excluded.super""",
        [
            (
                job_id,
                entry["t"],
                entry["co"],
                entry["url"],
                entry["stage"],
                as_date(entry["at"]),
                as_date(entry["since"]),
                entry.get("then") or "",
                bool(entry.get("super")),
            )
            for job_id, entry in state["track"].items()
        ],
    )


def write_plan(db, state):
    db.execute("DELETE FROM week_plan")
    db.executemany(
        "INSERT INTO week_plan VALUES (%s, %s, %s)",
        [(as_date(week), plan["days"], plan["place"]) for week, plan in state["plan"].items()],
    )
    db.executemany(
        "INSERT INTO week_job VALUES (%s, %s) ON CONFLICT DO NOTHING",
        [
            (as_date(week), job_id)
            for week, plan in state["plan"].items()
            for job_id in plan["jobs"]
        ],
    )


def write_scars(db, state):
    db.execute("DELETE FROM experience")  # its answers and needs go with it
    db.execute("DELETE FROM no_answer")
    scars = state["cards"].items()
    db.executemany(
        "INSERT INTO experience VALUES (%s, %s, %s, %s, %s, %s)",
        [
            (key, scar["group"], scar["did"], scar["how"], scar["result"], as_date(scar["at"]))
            for key, scar in scars
        ],
    )
    db.executemany(
        "INSERT INTO experience_answer VALUES (%s, %s, %s, %s)",
        [
            (key, step, answer["q"], answer["a"])
            for key, scar in scars
            for step, answer in enumerate(scar["raw"])
        ],
    )
    db.executemany(
        "INSERT INTO experience_need VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        [
            (key, need_id, position)
            for key, scar in scars
            for position, need_id in enumerate(scar["needs"])
        ],
    )
    db.executemany(
        "INSERT INTO no_answer VALUES (%s, %s, %s, %s)",
        [
            (topic, entry["s"], as_date(entry["at"]), entry["n"])
            for topic, entry in state["asks"].items()
        ],
    )


def write_writing(db, state):
    db.execute("DELETE FROM my_need")
    db.execute("DELETE FROM draft")
    db.executemany(
        "INSERT INTO my_need VALUES (%s, %s, %s, %s, %s, %s, %s)",
        [
            (need["id"], job_id, position, need["what"], need["quote"], need["must"], need["group"])
            for job_id, needs in state["mine"].items()
            for position, need in enumerate(needs)
        ],
    )
    db.executemany(
        "INSERT INTO draft VALUES (%s, %s, %s, %s)",
        [
            (
                *key.rsplit("|", 1),
                Jsonb({name: value for name, value in draft.items() if name != "at"}),
                as_date(draft["at"]),
            )
            for key, draft in state["drafts"].items()
        ],
    )


def write_days(db, state):
    """days I went to work, companies I put aside, the day I started training"""
    db.execute("DELETE FROM work_day")
    db.execute("DELETE FROM training")
    db.executemany(
        "INSERT INTO work_day VALUES (%s, %s) ON CONFLICT DO NOTHING",
        [(job_id, as_date(day)) for job_id, days in state["hits"].items() for day in days],
    )
    if isinstance(state.get("later"), dict):
        db.execute("DELETE FROM put_aside")
        db.executemany(
            "INSERT INTO put_aside VALUES (%s, %s)",
            [(company, as_date(at)) for company, at in state["later"].items()],
        )
    if state.get("train"):
        db.execute("INSERT INTO training (started) VALUES (%s)", (as_date(state["train"]),))


def write_plates_and_projects(db, state):
    for table in ("my_plate", "my_plate_none", "project_step"):
        db.execute(f"DELETE FROM {table}")
    plates = state["eat"].items()
    db.executemany(
        "INSERT INTO my_plate VALUES (%s, %s) ON CONFLICT DO NOTHING",
        [(job_id, plate) for job_id, chosen in plates for plate in chosen],
    )
    db.executemany(
        "INSERT INTO my_plate_none VALUES (%s)",
        [(job_id,) for job_id, chosen in plates if not chosen],
    )
    db.executemany(
        "INSERT INTO project_step VALUES (%s, %s) ON CONFLICT DO NOTHING",
        [(project, step) for project, steps in state["built"].items() for step in steps],
    )


def write_state(state):
    """all or nothing. Rows that did not change keep their time. A part an older page does not send is left as it is"""
    with psycopg.connect(DATABASE) as con, con.cursor() as db:
        db.execute("SELECT pg_advisory_xact_lock(8090)")  # two open tabs take turns
        write_choices(db, state)
        write_tracked(db, state)
        if "plan" in state:
            write_plan(db, state)
        newer = ("cards", "asks", "mine", "drafts", "hits")
        if all(isinstance(state.get(part), dict) for part in newer):
            write_scars(db, state)
            write_writing(db, state)
            write_days(db, state)
        write_plates_and_projects(db, state)
