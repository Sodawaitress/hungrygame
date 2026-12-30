"""Newest Stats NZ employment indicators -> data/market.json. Any doubt: keep the last good file and record why."""

import collections, csv, html, io, json, os, pathlib, re, time, zipfile
import requests
from fetch import DATA, today

S = "https://www.stats.govt.nz"
H = {"User-Agent": "Mozilla/5.0 (compatible; open-data reader)"}
MONTHS = (
    "january february march april may june july august september october november december".split()
)
NAMES = [
    "Accommodation and Food Services",
    "Administrative and Support Services",
    "Agriculture, Forestry and Fishing",
    "Arts and Recreation Services",
    "Construction",
    "Education and Training",
    "Electricity, Gas, Water and Waste Services",
    "Financial and Insurance Services",
    "Health Care and Social Assistance",
    "Information Media and Telecommunications",
    "Manufacturing",
    "Mining",
    "Other Services",
    "Professional, Scientific and Technical Services",
    "Public Administration and Safety",
    "Rental, Hiring and Real Estate Services",
    "Retail Trade",
    "Transport, Postal and Warehousing",
    "Wholesale Trade",
]


def build(blob, url):
    z = zipfile.ZipFile(io.BytesIO(blob))
    ind = collections.defaultdict(dict)
    tot = {}
    for r in csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8-sig"))):
        if not r["Data_value"]:
            continue
        if r["Group"] == "Industry by variable":
            ind[r["Series_title_2"]][r["Period"]] = float(r["Data_value"])
        if r["Group"] == "High level industry by variable" and (
            r["Series_title_1"],
            r["Series_title_2"],
            r["Series_title_3"],
        ) == ("Filled jobs", "All industries", "Actual"):
            tot[r["Period"]] = float(r["Data_value"])
    if set(ind) != set(NAMES):
        raise ValueError("industry list changed")
    end = max(tot)

    def row(d):
        p = sorted(d)
        n = len(p) - 1
        if (
            p[n] != end
            or n < 36
            or p[n - 36][:4] != str(int(end[:4]) - 3)
            or p[n - 36][5:] != end[5:]
        ):
            raise ValueError("months do not line up")
        pc = lambda k: round((d[p[n]] / d[p[n - k]] - 1) * 100, 1)
        return dict(
            jobs=int(d[p[n]]),
            y1=pc(12),
            y3=pc(36),
            line=[round(d[p[i]] / d[p[n - 36]] * 100, 1) for i in range(n - 36, n + 1, 12)],
        )

    rows = [dict(name=k, **row(d)) for k, d in ind.items()]
    total = row(tot)
    if not 1.5e6 < total["jobs"] < 5e6 or any(abs(r["y3"]) > 60 for r in rows):
        raise ValueError("numbers out of any plausible range")
    if end == "2026.10":
        for r in rows:
            if r["name"] == "Public Administration and Safety":
                r["note"] = "Includes temporary election staff in October"
    return dict(month=end, url=url, all=total, rows=sorted(rows, key=lambda r: -r["y3"]))


def main():
    f = DATA / "market.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    try:
        page = requests.get(S + "/large-datasets/csv-files-for-download/", headers=H, timeout=60)
        page.raise_for_status()
        links = re.findall(
            r"/assets/[^\"\s<>&]+/employment-indicators-([a-z]+)-(20\d\d)\.zip",
            html.unescape(page.text).replace("\\/", "/"),
        )
        full = {
            (int(y), MONTHS.index(m)): l
            for l, m, y in re.findall(
                r"(/assets/[^\"\s<>&]+/employment-indicators-([a-z]+)-(20\d\d)\.zip)",
                html.unescape(page.text).replace("\\/", "/"),
            )
            if m in MONTHS
        }
        if not full:
            raise LookupError("no file on the Stats NZ page")
        url = S + full[max(full)]
        if url != old.get("url"):
            time.sleep(10)
            r = requests.get(url, headers=H, timeout=60)
            r.raise_for_status()
            new = build(r.content, url)
            if new["month"] < old.get("month", ""):
                raise ValueError("older than what we have")
            old = new
        old["checked"] = today()
        old.pop("error", None)
        print("ok   market", old["month"])
    except Exception as e:
        old["error"] = f"{type(e).__name__}: {e}"[:200]
        print("KEEP market", old["error"])
    f.write_text(json.dumps(old, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
