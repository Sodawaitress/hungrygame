"""The stock book for jobs. data/moves.jsonl gets one line whenever a job arrives or leaves; lines are added, never edited.
Replaying the lines must give exactly the jobs that are open now, so a mistake shows up the same day."""

import json

from hunger.paths import DATA, today
from hunger.sources.casual_work import open_now


def load(name):
    file = DATA / name
    return json.loads(file.read_text()) if file.exists() else {}


def open_jobs(day):
    """What is really open now: id -> (employer, title, day it was first seen or posted)"""
    links, jobs = load("links.json"), {}
    for company, state in load("openings.json").items():
        for key, job in state.get("jobs", {}).items():
            jobs[f"{company}:{key}"] = (company, job["title"], job["posted"] or job["seen"] or day)
    for key, row in load("scout.json").items():
        if not links.get(key, {}).get("gone") and not (row["closes"] and row["closes"] < day):
            jobs["s:" + key] = (row["employer"], row["title"], row["first"])
    for key, row in open_now(day).items():
        jobs[key] = (row["employer"], row["title"], row["posted"] or day)
    for key, row in load("odd.json").get("rows", {}).items():
        if not row["closes"] or row["closes"] >= day:
            jobs["o:" + key] = (row["employer"], row["title"], row["first"])
    return jobs


def read_moves():
    file = DATA / "moves.jsonl"
    return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []


def replay(lines):
    still_open = {}
    for move in lines:
        if move["what"] == "out":
            still_open.pop(move["id"], None)
        else:
            still_open[move["id"]] = move
    return still_open


def main():
    day = today()
    lines = read_moves()
    on_the_books, open_now = replay(lines), open_jobs(day)
    gone = {move["id"] for move in lines if move["what"] == "out"}
    left_before = {(move["co"], move["title"]) for move in lines if move["what"] == "out"}
    moves = []
    for job_id in sorted(on_the_books.keys() - open_now.keys()):
        moves.append(
            dict(
                day=day,
                what="out",
                id=job_id,
                co=on_the_books[job_id]["co"],
                title=on_the_books[job_id]["title"],
                since=on_the_books[job_id]["since"],
            )
        )
        left_before.add((on_the_books[job_id]["co"], on_the_books[job_id]["title"]))
    for job_id in sorted(open_now.keys() - on_the_books.keys()):
        company, title, since = open_now[job_id]
        moves.append(
            dict(
                day=day,
                what="back"
                if job_id in gone
                else "again"
                if (company, title) in left_before
                else "in"
                if lines
                else "count",
                id=job_id,
                co=company,
                title=title,
                since=since,
            )
        )
    if moves:
        with (DATA / "moves.jsonl").open("a") as file:
            file.writelines(json.dumps(move, ensure_ascii=False) + "\n" for move in moves)
    assert replay(read_moves()).keys() == open_now.keys(), "the book does not match the shelf"
    print(
        {
            what: sum(move["what"] == what for move in moves)
            for what in ("count", "in", "again", "back", "out")
        },
        "open now",
        len(open_now),
    )


if __name__ == "__main__":
    main()
