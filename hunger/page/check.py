"""check.py          page must be sound, or it is not put online
check.py --health  is anything quietly going stale? non-zero makes GitHub email the owner"""

import datetime as dt, json, re, shutil, subprocess, sys, tempfile
from hunger.paths import DATA, ROOT, today
from hunger.page.webpage import read_data

D = dt.date.fromisoformat
day = today()
age = lambda d: (D(day) - D(d)).days if d else 999
state = json.loads((DATA / "openings.json").read_text())
market = json.loads((DATA / "market.json").read_text())
bad = []


def need(ok, msg):
    if not ok:
        bad.append(msg)


if "--health" in sys.argv:
    for c in json.loads((ROOT / "companies.json").read_text()):
        s = state.get(c, {})
        need(
            age(s.get("checked")) < 2,
            f"{c}: not confirmed since {s.get('checked')} ({s.get('error')})",
        )
    sc = DATA / "scout.json"
    if sc.exists():
        last = max(r["seen"] for r in json.loads(sc.read_text()).values())
        need(age(last) < 4, f"scout: nothing new since {last}")
    w, n = (
        json.loads((DATA / "written.json").read_text()),
        sum(len(s.get("jobs", {})) for s in state.values()),
    )
    need(len(w) >= n * 0.6, f"writer: only {len(w)} of {n} jobs have lines, is Llama answering?")
    wf = DATA / "writer.json"
    wr = json.loads(wf.read_text()) if wf.exists() else {}
    need(
        not wr.get("error"),
        f"writer: the model refused to answer ({wr.get('error')}), {wr.get('left')} ads waiting",
    )
    of = DATA / "odd.json"
    o = json.loads(of.read_text()) if of.exists() else {}
    need(
        age(o.get("checked")) < 4,
        f"odd: residency list not read since {o.get('checked')} ({o.get('error')})",
    )
    cf = DATA / "casual.json"
    [
        need(age(s["checked"]) < 4, f"chips: {n} not read since {s['checked']} ({s['error']})")
        for n, s in (json.loads(cf.read_text()) if cf.exists() else {}).items()
    ]
    from hunger.page.plates import RUNNING_LOW

    m = [json.loads(l) for l in (DATA / "menu.jsonl").read_text().splitlines()][
        -2:
    ]  # said once, on the day it drops, not every day after
    if len(m) == 2:
        [
            need(
                m[1][k] >= RUNNING_LOW or m[0][k] < RUNNING_LOW,
                f"menu: only {m[1][k]} {k} left, find another source",
            )
            for k in ("chips", "chicken", "cake")
        ]
    need(
        age(market.get("checked")) < 7,
        f"market: not checked since {market.get('checked')} ({market.get('error')})",
    )
    need(
        market.get("month", "") >= (D(day) - dt.timedelta(days=100)).strftime("%Y.%m"),
        f"market: newest month is {market.get('month')}",
    )
else:
    page = (ROOT / "site/index.html").read_text()
    js = re.search(r"<script>(.*)</script>", page, re.S)[1]
    d = read_data(page)
    roles = [r for c in d["companies"] for r in c["roles"]]
    ids = [r["id"] for r in roles]
    need(d["day"] == day, f"page is dated {d['day']}, today is {day}")
    need(
        len(d["companies"]) >= 5 and len(roles) >= 60,
        f"too little: {len(d['companies'])} companies, {len(roles)} roles",
    )
    need(any(age(c["checked"]) == 0 for c in d["companies"]), "no company was confirmed today")
    need(len(set(ids)) == len(ids), "duplicate role ids")
    need(not set(ids) & set(d["closed"]), "a closed role is still listed")
    need(
        all(r["url"].startswith("https://") and r["en"] for r in roles),
        "role without title or https link",
    )
    need(set(d["legacy"].values()) <= set(ids), "old likes point nowhere")
    need(len(d["market"]["rows"]) == 19, "market table incomplete")
    need(
        all((ROOT / "site" / p["pic"]).exists() and p["sample"] for p in d["projects"]),
        "project guide lost its picture or code",
    )
    for k in ("chips", "chicken", "cake"):
        need(sum(k in r["eat"] for r in roles) >= 5, f"almost nothing on the menu: {k}")
    han = sorted(set(re.findall(r"[\u3000-\u9fff\uff00-\uffef]+", page)))
    need(not han, f"not English: {han[:5]}")
    if shutil.which("node"):
        with tempfile.NamedTemporaryFile("w", suffix=".js") as f:
            f.write(js)
            f.flush()
            need(
                subprocess.run(["node", "--check", f.name], capture_output=True).returncode == 0,
                "page script does not parse",
            )
print("\n".join("PROBLEM " + b for b in bad) or "all good")
sys.exit(bool(bad))
