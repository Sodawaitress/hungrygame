"""python tests/test_shelf.py   when an ad closes, and when a job comes off the shelf. Lines copied from real pages"""

import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent.parent)]
from hunger.reading.closing_day import closes_on, closing_days
from hunger.sources import scouted_links as links
from hunger.sources.job_moves import closing_day, off_the_shelf

PAGES = {
    "Role 5 year fixed term\nClosing date 19 July 2026\nApply": ["2026-07-19"],
    "Applications close at 5pm on Wednesday, 3 September 2025.": ["2025-09-03"],
    "Applications for this role close at 5pm on Thursday 12 March 2026": ["2026-03-12"],
    "Applications close: 17th of January, 2027": ["2027-01-17"],
    "Closing date: 11-Jan-2027": ["2027-01-11"],
    "Applications close on the: 31/07/2025": ["2025-07-31"],
    "Apply by 15 Jan 2027": ["2027-01-15"],
    "Applications close 16 August 2026\nCloses on 04 Jan 2027 23:55": ["2026-08-16", "2027-01-04"],
    "Council is closed between 23 December 2026 and 5 January 2027": [],
    "Another job. Closes: Jan 31, 2027": [],
    "Applications close: Sunday 11 October": [],
    "Applications close soon. Posted 3 March 2026": [],
    "Applications close 31 February 2026": [],
}


class Page:
    status_code = 200
    headers = {"content-type": "text/html; charset=utf-8"}

    def __init__(self, text):
        self.text = text


def main():
    for text, days in PAGES.items():
        assert closing_days(text) == days, (text, closing_days(text))
    print("PASS a closing day is read only when the page ties it to applying, with its year")

    assert closes_on(["2026-08-16", "2027-01-04"], "2026-12-31") == "2027-01-04"
    assert closes_on(["2027-01-11", "2027-01-15"], "2026-12-31") == "2027-01-11"
    assert closes_on(["2025-01-01", "2026-01-01"], "2026-12-31") == "2026-01-01"
    ad = dict(closes="2026-12-23", seen="2026-12-20")
    assert closing_day(ad, dict(closes=["2027-01-15"]), "2026-12-31") == "2027-01-15"
    assert not off_the_shelf(ad, dict(closes=["2027-01-15"]), "2026-12-31")
    assert off_the_shelf(ad, {}, "2026-12-31") == "closed 2026-12-23"
    ad["closes"] = ""
    assert not off_the_shelf(ad, {}, "2027-01-10") and off_the_shelf(ad, {}, "2027-01-11")
    assert not off_the_shelf(ad, dict(ok="2027-01-09"), "2027-01-11")
    print(
        "PASS a longer deadline puts a job back, a passed one takes it off, and silence has a limit"
    )

    job = dict(title="Venue Technician", employer="Hall", url="https://museumsaotearoa.org.nz/1")
    links.requests.get = lambda *_, **__: Page("<p>Venue Technician. Closing date 19 July 2026</p>")
    assert links.visit(job) == "?" and links.closing[job["url"]] == ["2026-07-19"]
    entry = links.new_entry(dict(ok="2026-07-01"), "?", job["url"], "2026-12-31")
    assert entry["closes"] == ["2026-07-19"]
    links.requests.get = lambda *_, **__: Page("<h1>CLOSED - Venue Technician</h1>")
    assert links.visit(job) == "gone"
    print("PASS a listing site cannot prove a job is open, but its closing day counts")


if __name__ == "__main__":
    main()
