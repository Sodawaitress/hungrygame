"""Private scores.csv -> data/scout.json, public fields only. Runs beside the private file, so nothing else leaves it.
usage: scout_export.py scores.csv out.json"""

import csv
import hashlib
import json
import re
import sys

KEEP = re.compile(
    r"fixed.term|part.time|casual|contract|maternity|volunteer|graduate|seasonal|FTE|^\(?[~\d.,–/ ]+ ?h\b|\$|full.time",
    re.I,
)
SKIP = re.compile(
    r"coffee chat|hidden market|talent pool|\bcold\b|outreach|EOI|expressions? of interest|title not|not captur|not shown|^Job NZ-|^DOC roles|;",
    re.I,
)
NOBODY = re.compile(
    r"not (shown|named|stated)|unknown|unnamed|confidential|various|jobs\.govt|^\(|^\W*$|;", re.I
)
ABROAD = re.compile(r"australia|vanuatu|mesa|wyndham|sydney|melbourne|brisbane|\bUS\b|\bUK\b", re.I)


def clean(s, title=False):
    s = re.sub(
        r"\s*\(([^()]*)\)",
        lambda m: (
            m[0]
            if title
            and KEEP.search(m[1])
            and not re.search(r"card|listing|version|\bad\b|re-check|row|\d{5}", m[1])
            else ""
        ),
        s or "",
    )
    return re.sub(r"\s+", " ", re.sub(r"\s*\([^)]*$|^\d{4,} ", "", s)).strip(" -–—·")


def main(src, out):
    rows = {}
    for r in csv.DictReader(open(src, encoding="utf-8")):
        m = re.match(r"https://[^\s;,)]+", r["link"].strip())
        path = m and re.sub(r"https://[^/]+/?", "", m[0])
        t, e = clean(r["title"], True), clean(r["employer"])
        if (
            not m
            or len(path) < 6
            or not t
            or not e
            or SKIP.search(r["title"])
            or NOBODY.search(r["employer"])
            or ABROAD.search(r["city"])
        ):
            continue
        if "seek." in m[0] and not re.search(r"/job/\d+", m[0]):
            continue  # a search page is not an ad
        if re.search(r"[?&](token|key|auth|email|trk)", m[0], re.I) or "@" in m[0]:
            continue
        url = m[0].split("?")[0] if re.search(r"seek\.|linkedin\.", m[0]) else m[0]
        c = re.search(r"20\d\d-\d\d-\d\d", r["closing"])
        k = hashlib.sha1((e + t).lower().encode()).hexdigest()[:10]
        rows[k] = dict(
            title=t,
            employer=e,
            city=c0
            if not re.search(
                r"not (shown|stated)|various|flexible",
                c0 := clean(re.split(r"[;(/]", r["city"])[0]),
                re.I,
            )
            else "",
            url=url,
            closes=c[0] if c else "",
            first=min(r["date"], rows.get(k, r)["first"] if k in rows else r["date"]),
            seen=r["date"],
        )
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(len(rows), "public rows")


if __name__ == "__main__":
    main(*sys.argv[1:3])
