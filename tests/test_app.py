"""Runs against a throwaway database that is dropped at the end. Needs PostgreSQL running. python local/test_app.py"""

import os
import pathlib
import sys

os.environ["HUNGRY_DB"] = "postgresql://localhost/hungrygame_test"
sys.path[:0] = [str(pathlib.Path(__file__).parent.parent / d) for d in ("local", "")]
sys.argv.append("--site")
import json
from concurrent.futures import ThreadPoolExecutor

import app
import psycopg


def drop():
    with psycopg.connect("postgresql://localhost/postgres", autocommit=True) as c:
        c.execute("DROP DATABASE IF EXISTS hungrygame_test WITH (FORCE)")


def one(s, *a):
    with psycopg.connect(app.DATABASE) as c:
        return c.execute(s, a).fetchone()[0]


def page(n, gone=()):
    return (
        '<script type="application/json" id="data">'
        + json.dumps(
            dict(
                companies=[
                    dict(
                        id=f"c{i}",
                        name=f"Co {i}",
                        place="Nelson",
                        scene="plant",
                        roles=[
                            dict(
                                id=f"j{i}",
                                en=f"Job {i}",
                                url="https://x",
                                where=["Nelson"],
                                pay=None,
                                posted="2030-01-01",
                                deadline="",
                                eat=["chips"],
                                flags=["skill"],
                                want=["sql"],
                            )
                        ],
                    )
                    for i in range(n)
                    if i not in gone
                ]
            )
        )
        + "</script>"
    )


drop()
try:
    app.make_database()
    app.make_database()
    assert app.read_state() is None
    app.save_jobs(page(60))
    app.save_jobs(page(60))
    assert one("SELECT count(*) FROM job") == 60 and one("SELECT count(*) FROM job_tag") == 180
    print("PASS loading twice doubles nothing")
    P = (
        page(60)
        .replace(
            '"id": "j1"',
            '"needs": [{"id": "n-1", "what": "SQL", "must": true, "group": "code"}], "licence": [], "id": "j1"',
        )
        .replace('"id": "j2"', '"needs": [], "licence": [], "id": "j2"')
    )
    app.save_jobs(P)
    app.save_jobs(P)
    assert (
        one("SELECT count(*) FROM job_need") == 1
        and one("SELECT quote FROM job_need") == "SQL"
        and one("SELECT string_agg(id, ',' ORDER BY id) FROM job WHERE ad_read") == "j1,j2"
    )
    app.save_jobs(page(60))
    assert one("SELECT count(*) FROM job_need") == 0
    print("PASS what ads ask for is stored once, and an unread ad is not an ad that asks nothing")
    s = dict(
        have=["sql"],
        heart=["c1", "c2", "old"],
        **{"pass": ["c3"]},
        why={"c1": ["place:Nelson", "pay:The pay"], "c3": ["place:Nelson"]},
        eat={"j1": ["cake"], "j2": []},
        built={"stock": [0, 2]},
        track={
            "j1": dict(
                t="Job 1",
                co="Co 1",
                url="https://x",
                stage=2,
                at="2030-01-01",
                since="2030-01-02",
                then="j4",
                super=True,
            )
        },
        plan={"2030-01-07": dict(days=["Tue"], place="Library", jobs=["j1", "j4"])},
    )
    s |= dict(
        cards={
            "k-1": dict(
                group="care",
                did="Counted stock",
                how="By hand",
                result=None,
                needs=["n-2", "n-1"],
                raw=[dict(q="When?", a="May"), dict(q="You?", a="")],
                at="2030-01-01",
            )
        },
        asks={"data": dict(s="later", at="2030-01-01", n=3)},
        mine={
            "s:1": [
                dict(id="m-2", what="Carbon", quote="Carbon.", must=True, group="data"),
                dict(id="m-1", what="Maps", quote="Maps", must=False, group="other"),
            ]
        },
        drafts={
            "s:1|m-2": dict(
                card="k-1",
                title="T",
                company="C",
                need="Carbon",
                v=["one", "two"],
                q=dict(k="why", q="Why?"),
                at="2030-01-01",
            )
        },
        hits={"s:1": ["2030-01-01", "2030-01-02"]},
        later={"c4": "2030-01-01"},
        train="2030-01-01",
    )
    app.write_state(s)
    r = app.read_state()
    assert {k: sorted(v) if isinstance(v, list) else v for k, v in r.items()} == {
        k: sorted(v)
        if isinstance(v, list)
        else {a: sorted(b) if isinstance(b, list) and k != "mine" else b for a, b in v.items()}
        if isinstance(v, dict)
        else v
        for k, v in s.items()
    }, r
    print("PASS what goes in comes back the same, even a company the page has lost")
    app.write_state(
        {
            k: v
            for k, v in s.items()
            if k not in ("plan", "cards", "asks", "mine", "drafts", "hits", "later", "train")
        }
    )
    assert (
        app.read_state()["plan"] == s["plan"]
        and app.read_state()["cards"] == s["cards"]
        and app.read_state()["drafts"] == s["drafts"]
        and one("SELECT sent || ',' || answered FROM answers") == "1,0"
    )
    print("PASS an older page does not wipe the weekly plan")
    t = one("SELECT at FROM choice WHERE company_id = 'c1'")
    app.write_state({**s, "heart": ["c1", "old"], "pass": ["c3", "c2"]})
    app.write_state({**s, "heart": ["c1"], "pass": ["c3"]})
    assert (
        one("SELECT at FROM choice WHERE company_id = 'c1'") == t
        and one(
            "SELECT string_agg(coalesce(was, '-') || '>' || coalesce(became, '-'), ' ' ORDER BY id) FROM choice_event WHERE company_id = 'c2'"
        )
        == "->like like>pass pass>-"
    )
    print("PASS every change of mind is in the book, and what did not change keeps its time")
    assert one("SELECT liked || ',' || passed FROM reasons_so_far WHERE what = 'Nelson'") == "1,1"
    print("PASS reasons are counted from both sides")
    app.save_jobs(page(60, gone={1}))
    assert (
        one("SELECT open FROM job WHERE id = 'j1'") is False and "c1" in app.read_state()["heart"]
    )
    try:
        app.save_jobs(page(5))
        assert False
    except ValueError:
        assert one("SELECT count(*) FROM job WHERE open") == 59
    print("PASS a job that left is closed but the like stays; a broken page changes nothing")
    try:
        app.write_state({**s, "track": {"j1": {**s["track"]["j1"], "stage": 99}}, "have": []})
        assert False
    except psycopg.errors.CheckViolation:
        assert app.read_state()["have"] == ["sql"]
    print("PASS a bad save is refused whole")
    was = app.read_state()
    app.merge_changes({"have": {"add": ["new"], "del": []}})
    app.merge_changes({"cards": {"set": {"k-9": {**was["cards"]["k-1"], "needs": []}}, "del": []}})
    r = app.read_state()  # two pages, neither knows of the other
    assert (
        set(r["have"]) == set(was["have"]) | {"new"}
        and set(r["cards"]) == set(was["cards"]) | {"k-9"}
        and r["drafts"] == was["drafts"]
        and r["track"] == was["track"]
    )
    app.save({k: was[k] for k in ("have", "heart", "pass", "why", "track", "eat", "built")})
    assert app.read_state()["cards"] == r["cards"] and "new" in app.read_state()["have"]
    h = was["heart"][0]
    app.merge_changes({"pass": {"add": [h], "del": []}})
    assert h in app.read_state()["pass"] and h not in app.read_state()["heart"]
    app.merge_changes({"cards": {"set": {}, "del": ["k-9"]}})
    assert "k-9" not in app.read_state()["cards"]
    app.write_state(was)
    assert app.read_state() == was or {k for k in was if app.read_state()[k] != was[k]} <= {
        "have",
        "heart",
        "pass",
    }
    print(
        "PASS a page sends only what it changed: two open pages do not undo each other, an old page removes nothing"
    )
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda i: app.write_state({**s, "have": [f"k{i}"]}), range(24)))
    assert one("SELECT count(*) FROM have_skill") == 1
    print("PASS many tabs at once: one clean result")
    r = app.read_pasted_ad(
        "About you\n3+ years with spreadsheets\nFull driver licence\nNice to have\nGIS mapping\nYou must have the right to work in New Zealand."
    )
    assert [(x["what"], x["must"], x["group"]) for x in r[:3]] == [
        ("3+ years with spreadsheets", True, "data"),
        ("GIS mapping", False, r[1]["group"]),
        ("Full driver licence", True, "paper"),
    ] and "right to work" in r[-1]["quote"], r
    assert [
        x["what"]
        for x in app.read_pasted_ad("Strong Excel skills\nClear writing\nKnowledge of forests")
    ] == ["Strong Excel skills", "Clear writing", "Knowledge of forests"]
    print("PASS a pasted ad is sorted: must, nice, papers, who may apply")
    import tempfile

    import papers

    with tempfile.TemporaryDirectory() as T:
        os.environ["HUNGRY_LIBRARY"] = T
        d = pathlib.Path(T, "applications", "Co")
        e = d.with_name("Old")
        d.mkdir(parents=True)
        e.mkdir()
        (d / "ad.md").write_text("https://nz.seek.com/job/12345678")
        (d / "me-cover-letter-Co.md").write_text("x")
        (d / "me-CV-Co.md").write_text(
            "**A** <script>1</script> [b **c**]{.muted} [x](javascript:1)"
        )
        F = dict(
            head="Me",
            tail="Bye",
            tips=[],
            parts=[
                dict(id=i, ask=i, need=[], steps=[], facts=[], voices=[]) for i in ("why", "me")
            ],
        )
        for x in (d, e):
            (x / "frame.json").write_text(json.dumps(F))
        (e / "mine.json").write_text(
            json.dumps(
                {
                    "why": dict(text="My old words", at="2020-01-01 10:00"),
                    "me": dict(text=" ", at="2020-01-01 10:00"),
                }
            )
        )

        def no(code, f, *a):
            try:
                f(*a)
                return False
            except papers.HTTPException as x:
                return x.status_code == code

        P = papers.papers("https://nz.seek.com/job/12345678/apply")
        assert (
            P["dir"] == "Co"
            and [p["title"] for p in P["papers"]] == ["My letter", "My CV", "The ad"]
            and papers.papers("https://nz.seek.com/job/1234567") is None
            and papers.papers("https://nz.seek.com/job/123456789") is None
        )
        assert P["parts"][0]["before"] == ["My old words"] and P["parts"][1]["before"] == []
        papers.save_part(dict(dir="Co", id="me", text="Mine now"))
        assert (
            (d / "me-cover-letter-Co.md").read_text() == "Me\n\nMine now\n\nBye\n"
            and papers.my_words_so_far()[0]["text"] == "Mine now"
            and len(papers.my_words_so_far()) == 2
        )
        r = papers.read_paper("Co", "me-CV-Co.md")
        assert (
            "<script" not in r["html"]
            and "javascript" not in r["html"]
            and '<span class="muted">b <strong>c</strong></span>' in r["html"]
        ), r
        papers.save_paper(dict(dir="Co", name="me-CV-Co.md", text="new", mark=r["mark"]))
        assert (
            no(
                409,
                papers.save_paper,
                dict(dir="Co", name="me-CV-Co.md", text="late", mark=r["mark"]),
            )
            and (d / "me-CV-Co.md").read_text() == "new"
            and "**A**" in next((d / ".history").glob("*-me-CV-Co.md")).read_text()
        )
        assert (
            no(404, papers.read_paper, "..", "a.md")
            and no(404, papers.read_paper, "Co", "../x.md")
            and no(404, papers.read_paper, "Co", "frame.json")
            and no(400, papers.save_part, dict(dir="Co", id="nope", text="x"))
        )
        assert papers.about_me() is None and no(
            404, papers.save_part, dict(dir="me", id="known", text="x")
        )
        m = papers.library() / "me"
        m.mkdir()
        (m / "dig.json").write_text(
            json.dumps(
                dict(
                    sites=[
                        dict(
                            id="farm",
                            name="The farm",
                            when="2023",
                            clue="Four zones.",
                            qs=[
                                dict(id="farm-1", k="why", ask="What grew?"),
                                dict(id="farm-2", k="me", ask="And me?"),
                            ],
                        )
                    ],
                    prompts=[dict(id="known", ask="People come to me when")],
                )
            )
        )
        papers.save_dig(dict(id="farm-1", text=" 南瓜 "))
        assert (
            papers.save_dig(dict(id="farm-2", text="patience"))[0]["t"] == "patience"
            and no(400, papers.save_dig, dict(id="nope", text="x"))
            and [a["t"] for a in papers.papers("https://nz.seek.com/job/12345678")["acorns"]]
            == ["patience", "南瓜"]
        )
        assert [a["t"] for a in papers.save_dig(dict(id="farm-2", text=" "))] == ["南瓜"]
        papers.save_part(dict(dir="me", id="known", text="it is broken"))
        q = papers.about_me()
        assert (
            q["parts"][0]["mine"] == "it is broken"
            and q["sites"][0]["qs"][0]["text"] == "南瓜"
            and q["parts"][0]["facts"] == ["Four zones."]
        )
        assert (
            papers.save_pocket(dict(dir="Co", id="me", add=["nut|a", "nut|b", "nut|a"]))
            == ["nut|a", "nut|b"]
            and papers.save_pocket(dict(dir="Co", id="me", drop="nut|a")) == ["nut|b"]
            and papers.papers("https://nz.seek.com/job/12345678")["parts"][1]["pocket"] == ["nut|b"]
            and no(400, papers.save_pocket, dict(dir="Co", id="nope", add=["x"]))
            and no(400, papers.save_pocket, dict(dir="Co", id="me", add=[1]))
        )
        print(
            "PASS what I dig up about myself is kept as I said it, lies in every letter, and my pocket remembers what I picked up"
        )
        (d / "polish.json").write_text(
            json.dumps({"me": [{"from": "now", "to": "today", "why": "w"}]})
        )
        papers.save_line(dict(id="me", text="Their line"))
        (papers.library() / "lessons.json").write_text(
            json.dumps({"drills": {"me": {"do": "I hear it", "min": 5}}, "shelf": [{"who": "A"}]})
        )
        assert (
            lambda q: (
                q["parts"][1]["drill"]["min"] == 5
                and q["parts"][0]["drill"] is None
                and len(q["lessons"]) == 1
            )
        )(papers.papers("https://nz.seek.com/job/12345678"))
        P = papers.papers("https://nz.seek.com/job/12345678")
        assert (
            P["parts"][1]["notes"][0]["to"] == "today"
            and P["parts"][1]["kept"] == ["Their line"]
            and P["parts"][1]["mine"] == "Mine now"
            and papers.save_line(dict(id="me", text="Their line", drop=1)) == []
            and no(400, papers.save_line, dict(id="../x", text="a"))
        )
        print(
            "PASS my papers: the right folder, only my words go into the letter, polish never touches them, older versions stay, nothing outside opens"
        )
finally:
    drop()
