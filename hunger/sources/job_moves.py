"""The stock book for jobs. data/moves.jsonl gets one line whenever a job arrives or leaves; lines are added, never edited.
Replaying the lines must give exactly the jobs that are open now, so a mistake shows up the same day."""

import json
from hunger.sources.casual_work import open_now
from hunger.paths import DATA, today


def load(n):
    f = DATA / n
    return json.loads(f.read_text()) if f.exists() else {}


def shelf(day):
    """What is really open now: id -> (employer, title, day it was first seen or posted)"""
    links, out = load("links.json"), {}
    for c, s in load("openings.json").items():
        for k, j in s.get("jobs", {}).items():
            out[f"{c}:{k}"] = (c, j["title"], j["posted"] or j["seen"] or day)
    for k, r in load("scout.json").items():
        if not links.get(k, {}).get("gone") and not (r["closes"] and r["closes"] < day):
            out["s:" + k] = (r["employer"], r["title"], r["first"])
    for k, r in open_now(day).items():
        out[k] = (r["employer"], r["title"], r["posted"] or day)
    for k, r in load("odd.json").get("rows", {}).items():
        if not r["closes"] or r["closes"] >= day:
            out["o:" + k] = (r["employer"], r["title"], r["first"])
    return out


def read():
    f = DATA / "moves.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def replay(lines):
    on = {}
    for m in lines:
        if m["what"] == "out":
            on.pop(m["id"], None)
        else:
            on[m["id"]] = m
    return on


def main():
    day = today()
    lines = read()
    on, now = replay(lines), shelf(day)
    gone = {m["id"] for m in lines if m["what"] == "out"}
    left = {(m["co"], m["title"]) for m in lines if m["what"] == "out"}
    new = []
    for i in sorted(on.keys() - now.keys()):
        new.append(
            dict(
                day=day,
                what="out",
                id=i,
                co=on[i]["co"],
                title=on[i]["title"],
                since=on[i]["since"],
            )
        )
        left.add((on[i]["co"], on[i]["title"]))
    for i in sorted(now.keys() - on.keys()):
        c, t, since = now[i]
        new.append(
            dict(
                day=day,
                what="back"
                if i in gone
                else "again"
                if (c, t) in left
                else "in"
                if lines
                else "count",
                id=i,
                co=c,
                title=t,
                since=since,
            )
        )
    if new:
        with (DATA / "moves.jsonl").open("a") as f:
            f.writelines(json.dumps(m, ensure_ascii=False) + "\n" for m in new)
    assert replay(read()).keys() == now.keys(), "the book does not match the shelf"
    print(
        {w: sum(m["what"] == w for m in new) for w in ("count", "in", "again", "back", "out")},
        "open now",
        len(now),
    )


if __name__ == "__main__":
    main()
