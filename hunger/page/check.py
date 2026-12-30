"""python -m hunger.page.check           page must be sound, or it is not put online
python -m hunger.page.check --health  is anything quietly going stale? non-zero makes GitHub email the owner"""

import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile

from hunger.page.plates import RUNNING_LOW
from hunger.page.webpage import read_data
from hunger.paths import DATA, ROOT, read_json, today

EVERYDAY_PLATES = ("chips", "chicken", "cake")
problems = []


def need(ok, message):
    if not ok:
        problems.append(message)


def age(day):
    """days since then; never means very old"""
    return (dt.date.fromisoformat(today()) - dt.date.fromisoformat(day)).days if day else 999


# ---- is anything going stale?
def check_companies():
    openings = read_json(DATA / "openings.json")
    for name in json.loads((ROOT / "companies.json").read_text()):
        state = openings.get(name, {})
        checked = state.get("checked")
        need(age(checked) < 2, f"{name}: not confirmed since {checked} ({state.get('error')})")
    jobs = sum(len(state.get("jobs", {})) for state in openings.values())
    lines = len(json.loads((DATA / "written.json").read_text()))
    need(
        lines >= jobs * 0.6, f"writer: only {lines} of {jobs} jobs have lines, is Llama answering?"
    )


def check_sources():
    ads = read_json(DATA / "scout.json")
    if ads:
        last = max(ad["seen"] for ad in ads.values())
        need(age(last) < 4, f"scout: nothing new since {last}")
    writer = read_json(DATA / "writer.json")
    need(
        not writer.get("error"),
        f"writer: the model refused to answer ({writer.get('error')}), {writer.get('left')} ads waiting",
    )
    odd = read_json(DATA / "odd.json")
    need(
        age(odd.get("checked")) < 4,
        f"odd: residency list not read since {odd.get('checked')} ({odd.get('error')})",
    )
    for name, source in read_json(DATA / "casual.json").items():
        checked = source["checked"]
        need(age(checked) < 4, f"chips: {name} not read since {checked} ({source['error']})")


def check_menu():
    """said once, on the day a plate runs low, not every day after"""
    days = [json.loads(line) for line in (DATA / "menu.jsonl").read_text().splitlines()]
    if len(days) < 2:
        return
    before, now = days[-2:]
    for plate in EVERYDAY_PLATES:
        need(
            now[plate] >= RUNNING_LOW or before[plate] < RUNNING_LOW,
            f"menu: only {now[plate]} {plate} left, find another source",
        )


def check_market():
    market = read_json(DATA / "market.json")
    checked, month = market.get("checked"), market.get("month", "")
    need(age(checked) < 7, f"market: not checked since {checked} ({market.get('error')})")
    oldest = dt.date.fromisoformat(today()) - dt.timedelta(days=100)
    need(month >= oldest.strftime("%Y.%m"), f"market: newest month is {month or None}")


# ---- is the page sound?
def check_jobs(data):
    companies = data["companies"]
    jobs = [job for company in companies for job in company["roles"]]
    ids = [job["id"] for job in jobs]
    need(data["day"] == today(), f"page is dated {data['day']}, today is {today()}")
    need(
        len(companies) >= 5 and len(jobs) >= 60,
        f"too little: {len(companies)} companies, {len(jobs)} roles",
    )
    need(any(age(c["checked"]) == 0 for c in companies), "no company was confirmed today")
    need(len(set(ids)) == len(ids), "duplicate role ids")
    need(not set(ids) & set(data["closed"]), "a closed role is still listed")
    need(
        all(job["url"].startswith("https://") and job["en"] for job in jobs),
        "role without title or https link",
    )
    need(set(data["legacy"].values()) <= set(ids), "old likes point nowhere")
    for plate in EVERYDAY_PLATES:
        need(sum(plate in job["eat"] for job in jobs) >= 5, f"almost nothing on the menu: {plate}")


def check_rest(data, page):
    need(len(data["market"]["rows"]) == 19, "market table incomplete")
    need(
        all((ROOT / "site" / p["pic"]).exists() and p["sample"] for p in data["projects"]),
        "project guide lost its picture or code",
    )
    chinese = sorted(set(re.findall(r"[\u3000-\u9fff\uff00-\uffef]+", page)))
    need(not chinese, f"not English: {chinese[:5]}")


def check_script(page):
    if not shutil.which("node"):
        return
    script = re.search(r"<script>(.*)</script>", page, re.S)[1]
    with tempfile.NamedTemporaryFile("w", suffix=".js") as file:
        file.write(script)
        file.flush()
        result = subprocess.run(["node", "--check", file.name], capture_output=True)
    need(result.returncode == 0, "page script does not parse")


def main():
    if "--health" in sys.argv:
        check_companies()
        check_sources()
        check_menu()
        check_market()
    else:
        page = (ROOT / "site/index.html").read_text()
        data = read_data(page)
        check_jobs(data)
        check_rest(data, page)
        check_script(page)
    print("\n".join("PROBLEM " + problem for problem in problems) or "all good")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
