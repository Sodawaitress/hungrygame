"""Hunger Game on your own computer. The same page, but your likes, reasons and saved jobs go into PostgreSQL.
  python local/app.py            open http://localhost:8090   (today's page from the internet, or the last one kept)
  python local/app.py --site     use site/index.html built here instead
  local/always_on.sh install     on a Mac: open by itself when the computer starts, and again if it stops
Only this computer can reach it."""

import json
import os
import pathlib
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from urllib.request import urlopen

import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from hunger.page.webpage import read_data
from hunger.reading.ad_facts import who_can_apply
from hunger.reading.demands import heading_kind, read_demands, split_lines

sys.path.insert(0, str(HERE))
from database import (
    DATABASE,
    FEWEST_JOBS,
    make_database,
    read_state,
    save_jobs,
    write_state,
)
from forage import api as forage_api
from outside import api as outside_api
from papers import api

KEPT_PAGE = ROOT / ".cache" / "page.html"
PUBLIC_PAGE = "https://sodawaitress.github.io/hungrygame/"
PORT = int(os.environ.get("HUNGRY_PORT", 8090))
HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}


NEEDED_PARTS = {
    "have": list,
    "heart": list,
    "pass": list,
    "why": dict,
    "track": dict,
    "eat": dict,
    "built": dict,
}


def fetch_page(site=False):
    if site:
        return (ROOT / "site" / "index.html").read_text()
    try:
        html = urlopen(PUBLIC_PAGE, timeout=20).read().decode()
        count = sum(len(company["roles"]) for company in read_data(html)["companies"])
        if count < FEWEST_JOBS:
            raise ValueError(f"only {count} jobs")  # a broken page never replaces a good one
        KEPT_PAGE.parent.mkdir(exist_ok=True)
        new = KEPT_PAGE.with_suffix(".new")
        new.write_text(html)
        new.replace(KEPT_PAGE)
        return html
    except (OSError, ValueError) as error:
        if not KEPT_PAGE.exists():
            raise
        print("no fresh page, using the last one:", type(error).__name__)
        return KEPT_PAGE.read_text()


now_showing = {"day": None, "html": ""}


def current_page():
    if now_showing["day"] != datetime.now().strftime("%F %H"):  # look for a newer page once an hour
        html = fetch_page("--site" in sys.argv)
        print("%d companies, %d jobs in the database" % save_jobs(html))
        now_showing.update(day=datetime.now().strftime("%F %H"), html=html)
    return now_showing["html"]


@asynccontextmanager
async def start(_):
    make_database()
    current_page()
    yield


app = FastAPI(lifespan=start, docs_url=None, redoc_url=None)
app.include_router(api)
app.include_router(forage_api)
app.include_router(outside_api)


@app.middleware("http")
async def only_here(request: Request, answer):
    origin = request.headers.get("origin")
    if request.headers.get("host") not in HOSTS or (origin and origin.split("//")[-1] not in HOSTS):
        return HTMLResponse("This page only answers its own computer.", 403)
    return await answer(request)


@app.get("/", response_class=HTMLResponse)
def home():
    state = json.dumps(read_state(), ensure_ascii=False).replace("<", "\\u003c")
    return HTMLResponse(
        current_page().replace("<script>", f"<script>window.HG={state}</script>\n<script>", 1),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/{pic}.png")
def picture(pic: str):
    file = ROOT / "projects" / (pathlib.Path(pic).name + ".png")
    if not file.exists():
        raise HTTPException(404)
    return FileResponse(file)


def apply_changes(state, changes):
    """apply only what one page changed, so a page that has been open for hours cannot undo newer work"""
    for key, change in changes.items():
        if key not in EMPTY_STATE or not isinstance(change, dict):
            raise HTTPException(400, "not a change")
        if isinstance(EMPTY_STATE[key], list):
            state[key] = list(
                dict.fromkeys(
                    [item for item in state[key] if item not in change["del"]] + change["add"]
                )
            )
            opposite = {"heart": "pass", "pass": "heart"}.get(key)
            if opposite:
                state[opposite] = [item for item in state[opposite] if item not in change["add"]]
        elif isinstance(EMPTY_STATE[key], dict):
            state[key] = {
                name: value for name, value in state[key].items() if name not in change["del"]
            } | change["set"]
        else:
            state[key] = change["val"]
    return state


EMPTY_STATE = {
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


def merge_changes(changes):
    with psycopg.connect(DATABASE) as db:
        db.execute("SELECT pg_advisory_xact_lock(8091)")
        write_state(
            apply_changes({**EMPTY_STATE, **(read_state() or {})}, changes)
        )  # read, change, write: one page at a time


@app.patch("/api/state")
def save_change(changes: dict):
    try:
        merge_changes(changes)
    except (KeyError, TypeError, AttributeError) as error:
        raise HTTPException(400, "not a change") from error
    return {"ok": True}


@app.put("/api/state")
def save(state: dict):
    """a page from before changes were sent alone: take in what it has, remove nothing"""
    if any(
        not isinstance(state.get(key), kind) for key, kind in NEEDED_PARTS.items()
    ) or not isinstance(state.get("plan", {}), dict):
        raise HTTPException(400, "not the page's state")
    merge_changes(
        {
            key: {"add": state[key], "del": []}
            if isinstance(EMPTY_STATE[key], list)
            else {"set": state[key], "del": []}
            if isinstance(EMPTY_STATE[key], dict)
            else {"val": state[key]}
            for key in EMPTY_STATE
            if state.get(key)
        }
    )
    return {"ok": True}


def read_pasted_ad(text):
    """an ad you pasted -> what it asks for, by the same rules as the daily reading. Nothing leaves this computer"""
    has_no_heading = not any(heading_kind(line) == "must" for line in split_lines(text))
    demands = read_demands(
        "Requirements:\n" + text if has_no_heading and len(text) < 2500 else text
    ) or dict(needs=[], licence=[])
    quote = who_can_apply(text)[1]

    def as_row(need, group):
        quote = need.get("quote") or need["what"]
        return dict(what=need["what"], quote=quote, must=need["must"], group=group)

    return (
        [as_row(need, need["group"]) for need in demands["needs"]]
        + [as_row(need, "paper") for need in demands["licence"]]
        + ([dict(what=quote[:120], quote=quote, must=True, group="paper")] if quote else [])
    )


@app.post("/api/read")
def read_ad(body: dict):
    if not isinstance(body.get("text"), str) or len(body["text"]) > 20000:
        raise HTTPException(400, "send the ad's text")
    return read_pasted_ad(body["text"])


@app.get("/api/reasons")
def reasons():
    with psycopg.connect(DATABASE) as db:
        return [
            dict(about=about, what=what, liked=liked, passed=passed, companies=companies)
            for about, what, liked, passed, companies in db.execute(
                "SELECT * FROM reasons_so_far ORDER BY liked + passed DESC, what"
            )
        ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
