"""Newest Stats NZ employment indicators -> data/market.json. Any doubt: keep the last good file and record why."""

import collections, csv, html, io, json, re, time, zipfile
import requests
from hunger.paths import DATA, today

SITE = "https://www.stats.govt.nz"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; open-data reader)"}
MONTHS = (
    "january february march april may june july august september october november december".split()
)
INDUSTRIES = [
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


def read_figures(zipped, url):
    archive = zipfile.ZipFile(io.BytesIO(zipped))
    by_industry = collections.defaultdict(dict)
    total_by_month = {}
    for line in csv.DictReader(
        io.StringIO(archive.read(archive.namelist()[0]).decode("utf-8-sig"))
    ):
        if not line["Data_value"]:
            continue
        if line["Group"] == "Industry by variable":
            by_industry[line["Series_title_2"]][line["Period"]] = float(line["Data_value"])
        if line["Group"] == "High level industry by variable" and (
            line["Series_title_1"],
            line["Series_title_2"],
            line["Series_title_3"],
        ) == ("Filled jobs", "All industries", "Actual"):
            total_by_month[line["Period"]] = float(line["Data_value"])
    if set(by_industry) != set(INDUSTRIES):
        raise ValueError("industry list changed")
    newest_month = max(total_by_month)

    def figures_for(by_month):
        months = sorted(by_month)
        last = len(months) - 1
        if (
            months[last] != newest_month
            or last < 36
            or months[last - 36][:4] != str(int(newest_month[:4]) - 3)
            or months[last - 36][5:] != newest_month[5:]
        ):
            raise ValueError("months do not line up")
        change_since = lambda name: round(
            (by_month[months[last]] / by_month[months[last - name]] - 1) * 100, 1
        )
        return dict(
            jobs=int(by_month[months[last]]),
            y1=change_since(12),
            y3=change_since(36),
            line=[
                round(by_month[months[index]] / by_month[months[last - 36]] * 100, 1)
                for index in range(last - 36, last + 1, 12)
            ],
        )

    rows = [
        dict(name=months_back, **figures_for(by_month))
        for months_back, by_month in by_industry.items()
    ]
    total = figures_for(total_by_month)
    if not 1.5e6 < total["jobs"] < 5e6 or any(abs(row["y3"]) > 60 for row in rows):
        raise ValueError("numbers out of any plausible range")
    if newest_month == "2026.10":
        for line in rows:
            if line["name"] == "Public Administration and Safety":
                line["note"] = "Includes temporary election staff in October"
    return dict(
        month=newest_month, url=url, all=total, rows=sorted(rows, key=lambda row: -row["y3"])
    )


def main():
    file = DATA / "market.json"
    figures = json.loads(file.read_text()) if file.exists() else {}
    try:
        page = requests.get(
            SITE + "/large-datasets/csv-files-for-download/", headers=HEADERS, timeout=60
        )
        page.raise_for_status()
        links = re.findall(
            r"/assets/[^\"\s<>&]+/employment-indicators-([a-z]+)-(20\d\d)\.zip",
            html.unescape(page.text).replace("\\/", "/"),
        )
        files = {
            (int(year), MONTHS.index(month)): path
            for path, month, year in re.findall(
                r"(/assets/[^\"\s<>&]+/employment-indicators-([a-z]+)-(20\d\d)\.zip)",
                html.unescape(page.text).replace("\\/", "/"),
            )
            if month in MONTHS
        }
        if not files:
            raise LookupError("no file on the Stats NZ page")
        url = SITE + files[max(files)]
        if url != figures.get("url"):
            time.sleep(10)
            reply = requests.get(url, headers=HEADERS, timeout=60)
            reply.raise_for_status()
            newest = read_figures(reply.content, url)
            if newest["month"] < figures.get("month", ""):
                raise ValueError("older than what we have")
            figures = newest
        figures["checked"] = today()
        figures.pop("error", None)
        print("ok   market", figures["month"])
    except Exception as error:
        figures["error"] = f"{type(error).__name__}: {error}"[:200]
        print("KEEP market", figures["error"])
    file.write_text(json.dumps(figures, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
