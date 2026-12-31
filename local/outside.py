"""Doors out of this app: people I can meet, letters others really sent, and links I found myself.
They live in doors.json in the private folder. Its "feeds" name a library that shares its calendar; its next days are read from there, so nobody types them."""

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import requests
from fastapi import APIRouter, HTTPException
from papers import library, one_at_a_time, read_json_in, save_with_history

CALENDAR = "https://gateway.bibliocommons.com/v2/libraries/{library}/events/search"
EVENT_PAGE = "https://{library}.bibliocommons.com/v2/events/{id}"
KEEP_HOURS = 6
api = APIRouter()
kept_days = {}


def ask_calendar(name, words):
    reply = requests.get(
        CALENDAR.format(library=name),
        params={"q": words, "limit": 60},
        timeout=12,
        headers={"User-Agent": "library-diary/0.1 (personal use)"},
    )
    reply.raise_for_status()
    return reply.json()


def coming_days(answer, name, words, now):
    """each group once for each place, with its next three days; a cancelled day is left out"""
    places = {key: place["name"] for key, place in answer["entities"].get("locations", {}).items()}
    groups = {}
    for event in answer["entities"]["events"].values():
        day = event["definition"]
        wanted = all(word in day["title"].lower() for word in words.lower().split())
        if not wanted or day.get("isCancelled") or day["start"] < now:
            continue
        place = places.get(day.get("branchLocationId"), "")
        groups.setdefault((day["title"], place), []).append((day["start"], day["end"], event["id"]))
    return [
        dict(
            what=title,
            where=place,
            days=[dict(start=start, end=end) for start, end, _ in sorted(days)[:3]],
            url=EVENT_PAGE.format(library=name, id=min(days)[2]),
        )
        for (title, place), days in groups.items()
    ]


def days_from(feed):
    """None when the library does not answer; the last good answer is used first"""
    key = (feed["library"], feed["words"])
    asked, days = kept_days.get(key, (0, None))
    if time.time() - asked > KEEP_HOURS * 3600:
        try:
            now = f"{datetime.now():%FT%H:%M}"
            days = coming_days(ask_calendar(*key), *key, now)
            kept_days[key] = (time.time(), days)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass
    today = f"{datetime.now():%FT%H:%M}"
    return days and [group for group in days if group["days"][-1]["start"] >= today]


@api.get("/api/outside")
def outside():
    doors = read_json_in(library(), "doors.json")
    with ThreadPoolExecutor(4) as together:
        answers = list(together.map(days_from, doors.get("feeds", [])))
    days = [group for answer in answers for group in answer or []]
    return dict(
        days=sorted(days, key=lambda group: group["days"][0]["start"]),
        quiet=None in answers,
        rooms=doors.get("rooms", []),
        found=doors.get("found", []),
    )


@api.put("/api/outside")
def keep_link(body: dict):
    """a link I found out there, or one I throw away"""
    url, why = (str(body.get(key) or "").strip() for key in ("url", "why"))
    if not re.fullmatch(r"https?://[^\s/]+\.[^\s]+", url) or len(url) > 2000:
        raise HTTPException(400, "a link")
    with one_at_a_time:
        doors = read_json_in(library(), "doors.json")
        found = [link for link in doors.get("found", []) if link["url"] != url]
        if not body.get("drop"):
            found.insert(0, dict(url=url, why=why[:300], at=f"{datetime.now():%F}"))
        doors["found"] = found
        text = json.dumps(doors, ensure_ascii=False, indent=1)
        save_with_history(library() / "doors.json", text)
    return found
