"""The stock book for jobs. data/moves.jsonl gets one line whenever a job arrives or leaves; lines are added, never edited.
Replaying the lines must give exactly the jobs that are open now, so a mistake shows up the same day."""

import datetime as dt
import json

from hunger.paths import DATA, today
from hunger.reading.closing_day import closes_on
from hunger.sources.casual_work import open_now


def load(name):
    file = DATA / name
    return json.loads(file.read_text()) if file.exists() else {}


DAYS_UNSEEN = 21  # an ad without a closing day that nobody has seen for this long is taken off


def closing_day(ad, link, day):
    """the employer's page is newer than what the scout wrote down"""
    return closes_on(link.get("closes", []), day) or ad["closes"]


def off_the_shelf(ad, link, day):
    """why a searched job may not be shown any more; empty while it is good"""
    if link.get("gone"):
        return "page is gone or says closed"
    closes = closing_day(ad, link, day)
    if closes:
        return f"closed {closes}" if closes < day else ""
    last = max(ad["seen"], link.get("ok", ""))
    unseen = (dt.date.fromisoformat(day) - dt.date.fromisoformat(last)).days
    return f"not seen since {last}" if unseen > DAYS_UNSEEN else ""


def open_jobs(day):
    """What is really open now: id -> (employer, title, day it was first seen or posted)"""
    links, jobs = load("links.json"), {}
    for company, state in load("openings.json").items():
        for key, job in state.get("jobs", {}).items():
            jobs[f"{company}:{key}"] = (company, job["title"], job["posted"] or job["seen"] or day)
    for key, row in load("scout.json").items():
        if not off_the_shelf(row, links.get(key, {}), day):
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


def reasons_out(day):
    """job id -> why it left, for the jobs whose page we read"""
    links = load("links.json")
    return {
        "s:" + key: off_the_shelf(ad, links.get(key, {}), day)
        for key, ad in load("scout.json").items()
    }


def main():
    day = today()
    reasons = reasons_out(day)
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
                why=reasons.get(job_id) or "left its list",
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
