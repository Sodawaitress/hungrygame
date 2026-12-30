"""Break things on purpose, in a temporary folder, with fake feeds. No network."""

import copy
import json
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

os.environ["XD_DATA"] = tempfile.mkdtemp()
os.environ["XD_TODAY"] = "2027-02-01"
os.environ["XD_ADS"] = os.environ["XD_DATA"] + "/ads.json"
from hunger.sources import company_feeds as fetch

F = fetch.DATA / "openings.json"
ad = lambda i, **k: {
    **dict(
        id=f"j{i}",
        title=f"Engineer {i}",
        jobUrl=f"https://x/{i}",
        location="Auckland",
        publishedAt="2027-01-20T00:00:00",
        descriptionHtml="<p>Python</p>",
    ),
    **k,
}
feeds = {}
fetch.download = lambda n, k: feeds[n]() if callable(feeds[n]) else copy.deepcopy(feeds[n])
(root := pathlib.Path(tempfile.mkdtemp())).joinpath("companies.json").write_text(
    '{"a":"ashby","b":"ashby"}'
)
fetch.ROOT = root


def run(day, **f):
    os.environ["XD_TODAY"] = day
    feeds.update(f)
    fetch.main()
    return json.loads(F.read_text())


def boom():
    raise fetch.requests.ConnectionError("down")


A = {"jobs": [ad(i) for i in range(20)]}
B = {"jobs": [ad(i) for i in range(4)]}
s = run("2027-02-01", a=A, b=B)
assert len(s["a"]["jobs"]) == 20 and not any(j["seen"] for j in s["a"]["jobs"].values())
s = run("2027-02-02", a={"jobs": A["jobs"][1:] + [ad(99)]})
assert (
    s["a"]["closed"]["j0"]["on"] == "2027-02-02" and s["a"]["jobs"]["j99"]["seen"] == "2027-02-02"
)
print("PASS opened and closed the same day")
s = run("2027-02-03", a=boom)
assert (
    len(s["a"]["jobs"]) == 20
    and s["a"]["checked"] == "2027-02-02"
    and s["a"]["error"]
    and s["b"]["checked"] == "2027-02-03"
)
print("PASS one feed down: its list kept and marked, the other still updated")
s = run("2027-02-04", a={"jobs": []})
assert len(s["a"]["jobs"]) == 20 and s["a"]["held"]
s = run("2027-02-04", a={"jobs": []})
assert len(s["a"]["jobs"]) == 20
print("PASS sudden zero is held, also when run twice that day")
s = run("2027-02-05", a={"jobs": A["jobs"]})
assert (
    len(s["a"]["jobs"]) == 20
    and "held" not in s["a"]
    and "error" not in s["a"]
    and "j0" not in s["a"]["closed"]
)
print("PASS recovers by itself, reopened job is no longer closed")
run("2027-02-06", a={"jobs": []})
s = run("2027-02-07", a={"jobs": []})
assert s["a"]["jobs"] == {} and len(s["a"]["closed"]) >= 20
print("PASS real zero believed on the second day")
s = run("2027-02-08", b={"jobs": {"oops": 1}})
assert len(s["b"]["jobs"]) == 4 and "shape" in s["b"]["error"]
s = run("2027-02-09", b={"jobs": [ad(1, jobUrl="javascript:alert(1)")]})
assert len(s["b"]["jobs"]) == 4
print("PASS changed format or bad link is refused")
h = [json.loads(l) for l in (fetch.DATA / "history.jsonl").read_text().splitlines()]
assert len({(x["day"], x["company"]) for x in h}) == len(h)
print("PASS history has one line per company per day")

from hunger.writing import job_lines as writer

ad_text = "Repair solar collars in our Auckland lab. Record 200 test results each week. You have soldering experience. We cannot offer visa sponsorship."
got = writer.keep_sound_lines(
    dict(
        hook="Repair solar collars in Auckland",
        do=[
            "Repair solar collars",
            "Record 200 test results",
            "Record 500 test results",
            "Manage a warehouse",
        ],
        need=["Soldering experience", "Visa sponsorship offered", "Python"],
    ),
    "Technician",
    ad_text,
)
assert got == dict(
    hook="Repair solar collars in Auckland",
    do=["Repair solar collars", "Record 200 test results"],
    need=["Soldering experience"],
)
print("PASS Llama lines with invented words, numbers or visa claims are dropped")
assert (
    writer.keep_sound_lines(dict(do=["Fly to the moon"]), "Technician", ad_text) is None
    and writer.keep_sound_lines(dict(do="oops", hook=5), "Technician", ad_text) is None
)
print("PASS an answer that is mostly invented or broken is refused whole")
fetch.ADS.write_text(json.dumps({"a:1": dict(title="T", body="b", level="", day="2027-02-09")}))
writer.KEY = ""
writer.requests = type(
    "R",
    (),
    dict(
        post=staticmethod(lambda *a, **k: boom()), RequestException=fetch.requests.RequestException
    ),
)
writer.main()
assert json.loads((fetch.DATA / "copy.json").read_text()) == {}
print("PASS no Llama anywhere: carries on without lines")
assert json.loads((fetch.DATA / "writer.json").read_text())["left"] == 1
E = fetch.requests.HTTPError()
E.response = type(
    "X", (), dict(status_code=401, json=lambda s: {"error": {"code": "invalid_api_key"}})
)()
assert writer.error_reason(E) == "401 invalid_api_key"
print("PASS says why Llama did not answer")


def gone(*a, json=None, **k):
    if json["model"] == writer.ONLINE_MODELS[0]:
        raise E
    return type(
        "R",
        (),
        dict(
            status_code=200,
            raise_for_status=lambda s: None,
            json=lambda s: {
                "choices": [
                    {
                        "message": {
                            "content": '{"do": ["Repair solar collars", "Record test results"]}'
                        }
                    }
                ]
            },
        ),
    )()


E.response = type(
    "X", (), dict(status_code=404, json=lambda s: {"error": {"code": "model_not_found"}})
)()
writer.KEY, writer.MODEL = "x", writer.ONLINE_MODELS[0]
writer.requests.post = staticmethod(gone)
writer.time = type("T", (), dict(time=staticmethod(lambda: 0), sleep=staticmethod(lambda s: None)))
fetch.ADS.write_text(json.dumps({"a:1": dict(title="T", body=ad_text, level="", day="2027-02-09")}))
writer.main()
assert [c["by"] for c in json.loads((fetch.DATA / "copy.json").read_text()).values()] == [
    writer.ONLINE_MODELS[1]
]
print("PASS a retired model is replaced by the next one")


def spent(*a, json=None, **k):
    if json["model"] == writer.ONLINE_MODELS[0]:
        return type(
            "R", (), dict(status_code=429, text="Rate limit reached on tokens per day", headers={})
        )()
    return gone(json=json)


writer.QuotaUsedUp = type("Spent", (fetch.requests.RequestException,), {})
writer.MODEL = writer.ONLINE_MODELS[0]
writer.requests.post = staticmethod(spent)
(fetch.DATA / "copy.json").unlink()
writer.main()
assert [c["by"] for c in json.loads((fetch.DATA / "copy.json").read_text()).values()] == [
    writer.ONLINE_MODELS[1]
]
print("PASS the daily quota used up: the next model takes over")
writer.requests.post = staticmethod(
    lambda *a, **k: type(
        "R",
        (),
        dict(
            status_code=200,
            raise_for_status=lambda s: None,
            json=lambda s: {
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {
                            "content": '{"do": ["Repair solar collars", "Record test results"]}'
                        },
                    }
                ]
            },
        ),
    )()
)
assert writer.ask_model("T", "b") == {}
print("PASS an answer that was cut off is not used")
from hunger.sources import casual_work as casual

P = {
    "@type": "JobPosting",
    "title": "Cherry Pickers!! |5th January|",
    "description": "Full training provided",
    "datePosted": "2030-01-01",
    "validThrough": "2030-01-31",
    "hiringOrganization": {"name": "Orchard"},
    "jobLocation": {"address": "22 Hill Road, Alexandra, New Zealand"},
}
r = casual.job_row(P, "https://x")
assert (
    (r["title"], r["city"], r["flags"]) == ("Cherry Pickers 5th January", "Alexandra", ["noexp"])
    and casual.job_row({**P, "title": "Orchard Manager"}, "u")["flags"] == ["skill"]
    and casual.job_row({**P, "experienceRequirements": "3 years", "description": ""}, "u")["flags"]
    == ["skill"]
    and casual.job_row({**P, "title": "Accommodation For Work"}, "u") is None
    and casual.job_row(
        {**P, "jobLocation": {"address": {"addressLocality": "Perth", "addressCountry": "AU"}}}, "u"
    )
    is None
)
(fetch.DATA / "casual.json").write_text(
    json.dumps(
        {
            "b": {
                "checked": "2030-01-05",
                "error": None,
                "pages": {
                    "1": {"mod": "", "row": r},
                    "2": {"mod": "", "row": r},
                    "3": {"mod": "", "row": None},
                },
            }
        }
    )
)
assert len(casual.open_now("2030-01-06")) == 1 and not casual.open_now("2030-02-01")
(fetch.DATA / "casual.json").unlink()
print(
    "PASS chips: skilled work is shown and marked, overseas and unpaid work stays out, doubles are merged, a dead source fades"
)
S = casual.posting_from_text(
    "<title>Planting/Seasonal Jobs in NZ</title><p>Job Details</p><h1>Planting</h1><b>Hop Farm</b> • Ngatimoti, Nelson, New Zealand <i>Experience</i> Any experience <i>Salary</i> NZ$ Paid ($25.50) Posted: 3 days ago Category",
    "2030-01-02T00",
)
r = casual.job_row(S, "u")
assert (r["employer"], r["city"], r["pay"], r["posted"], r["flags"]) == (
    "Hop Farm",
    "Ngatimoti",
    "$25.50 an hour",
    "2030-01-02",
    [],
)
(fetch.DATA / "casual.json").write_text(
    json.dumps(
        {
            "b": {
                "checked": "2030-01-05",
                "error": None,
                "pages": {
                    "1": {"mod": "", "row": {**r, "pay": "$23 an hour"}},
                    "2": {"mod": "", "row": {**r, "title": "B"}},
                },
            }
        }
    )
)
assert sorted(len(x["flags"]) for x in casual.open_now("2030-01-06").values()) == [0, 1]
(fetch.DATA / "casual.json").unlink()
print("PASS chips: reads a page that only shows its facts as text")
from hunger.sources import unusual_work as odd

one = dict(
    id="abcdefabcdef99",
    title="Hill residency",
    organiser="Trust – Parks",
    type="Residency",
    country="NZ",
    city="Nelson",
    url="https://p.example/x",
    external_url="mailto:a@b.c",
    deadline="2030-01-05",
    funding={"range": "$600 a week"},
    description="Open to NZ citizens or permanent residents.",
    full_description="",
)
got = odd.rows_from(
    [
        one,
        {**one, "id": "zzzzzzzzzzzz", "type": "Grant"},
        {**one, "id": "yyyyyyyyyyyy", "country": "Global"},
    ]
)
assert (
    [(r["employer"], r["url"], r["flags"]) for r in got.values()]
    == [("Trust", "https://p.example/x", ["residents"])]
    and odd.who_may_apply("for New Zealand-based artists only") == "nzbased"
    and odd.who_may_apply("anyone") == "ask"
    and odd.quarter_end("2026-12-30") == "2026-12-31"
)
odd.requests.get = lambda *a, **k: type(
    "R",
    (),
    dict(
        text="<p>Hut wardens. Applications are now closed for the season</p>",
        raise_for_status=lambda s: None,
    ),
)()
assert odd.check_standing(dict(url="https://x", see="hut wardens"), {}, "2030-01-01") is None
print("PASS odd ones: residents-only is marked, grants stay out, a closed page comes off")
from hunger.sources import job_moves as moves


def book(j, day):
    os.environ["XD_TODAY"] = day
    (fetch.DATA / "scout.json").write_text("{}")
    (fetch.DATA / "openings.json").write_text(
        json.dumps({"co": {"jobs": {k: dict(title=t, posted="", seen=day) for k, t in j.items()}}})
    )
    moves.main()


f = fetch.DATA / "moves.jsonl"
f.unlink(missing_ok=True)
kept = {
    n: (fetch.DATA / n).read_text() if (fetch.DATA / n).exists() else None
    for n in ("scout.json", "openings.json")
}
was_day = os.environ.get("XD_TODAY")
book({"1": "Cook", "2": "Baker"}, "2030-01-01")
book({"2": "Baker", "3": "Waiter"}, "2030-01-02")
book({"2": "Baker", "3": "Waiter", "9": "Cook"}, "2030-01-20")
book({"2": "Baker", "3": "Waiter", "9": "Cook"}, "2030-01-20")
assert [m["what"] for m in moves.read_moves()] == ["count", "count", "out", "in", "again"]
print("PASS stock book: arrivals, exits and a reposted job, and a second run adds nothing")
for n, t in kept.items():
    (fetch.DATA / n).unlink() if t is None else (fetch.DATA / n).write_text(t)
os.environ.pop("XD_TODAY") if was_day is None else os.environ.__setitem__("XD_TODAY", was_day)
from hunger.page.plates import guess_plates

assert all(
    "cake" not in guess_plates(t)
    for t in ("Housekeeper", "House Keeper", "Host / Housekeepers", "Bookkeeper", "Storekeeper")
) and guess_plates("Bee Keeper") == guess_plates("Keeper") == ["cake"]
assert guess_plates("Assistant Penguin Keeper (Casual)") == ["chips", "cake"] and guess_plates(
    "Drama Tutor", "contractor, $60/h"
) == ["cake"]
assert (
    guess_plates("Analyst", "$95-105k") == ["chicken"]
    and guess_plates("Analyst", "$60-70k", accredited=True) == []
    and guess_plates("Engineer", flags=["nationality"], accredited=True) == []
)
print("PASS menu: low pay or citizenship rules are never chicken")
from hunger.sources import scouted_links as links

links.NEVER_VISIT = __import__("re").compile("never")
links.time = writer.time
(fetch.DATA / "scout.json").write_text(
    json.dumps({"k": dict(title="T", url="https://x.nz/job/1", closes="")})
)


def visit(day, answer):
    os.environ["XD_TODAY"] = day
    links.visit = lambda r: answer
    links.main()
    return json.loads((fetch.DATA / "links.json").read_text())["k"]


assert (
    visit("2027-02-10", "gone") == {"miss": "2027-02-10"}
    and visit("2027-02-10", "?") == {"miss": "2027-02-10"}
    and visit("2027-02-11", "gone")["gone"] == "2027-02-11"
)
print("PASS a site that does not answer never reopens a closed ad")
from hunger.reading.ad_facts import who_can_apply

for body, marks in [
    ("Must hold NZ citizenship, residency, or a valid NZ work visa.", ["rights"]),
    ("Must have a working holiday visa.", ["whv"]),
    ("Working holidays are OK but Sponsorship is not available.", ["nosponsor"]),
    ("Must already be a New Zealand resident.", ["residents"]),
    ("We will consider visa sponsorship for the right candidate.", ["visa"]),
    (
        "Applicants must have the right to work in New Zealand. Visa sponsorship is not available.",
        ["rights", "nosponsor"],
    ),
    ("Own our media sponsorships. Book travel visas and itinerary formatting.", []),
    ("Tell us your visa status.", []),
    (
        "Under these Regulations, you may be ineligible for this role if you do not hold citizenship of Australia, Japan, New Zealand, Switzerland, the European Union, or a country that is part of NATO, or if you hold ineligible dual citizenship.",
        [],
    ),
]:
    assert who_can_apply(body)[0] == marks, (body, who_can_apply(body))
assert who_can_apply("Pick apples.") == ([], "") and who_can_apply(
    "x " * 40 + "must have the right to work in NZ " + "y " * 40
)[1].startswith("… x")
print("PASS who can apply: only what the ad says, in its own words")
from hunger.reading.demands import read_demands, with_ids

A = read_demands(
    "About us\nWe are looking for growth.\nWhat you'll do\nWrite Python every day.\nWhat you'll bring\n3+ years of SQL\nFull driver licence\nClear writing\nNice to have\nGo or Rust\nBenefits\nExcellent communication skills training"
)
assert [(n["what"], n["must"]) for n in A["needs"]] == [
    ("3+ years of SQL", True),
    ("Clear writing", True),
    ("Go or Rust", False),
] and [n["what"] for n in A["licence"]] == ["Full driver licence"]
assert (
    read_demands("Pick apples in the sun. No experience needed.") == dict(needs=[], licence=[])
    and read_demands("Pick apples. Experience and skills matter here.") is None
    and read_demands("Must be reliable.", strict=True) is None
)
assert [
    n["what"]
    for n in read_demands(
        "What you'll bring\nExperience working with data\nKnowledge of forests\nExperience required:\nClear writing"
    )["needs"]
] == ["Experience working with data", "Knowledge of forests", "Clear writing"]
from hunger.reading.employer import employer_sentence

assert (
    employer_sentence(
        "Join us!\nKanes Strawberries is a small, family-owned strawberry farm in Cambridge.",
        "Kanes Strawberries Ltd",
    )
    == "Kanes Strawberries is a small, family-owned strawberry farm in Cambridge."
)
assert not employer_sentence(
    "Kanes Strawberries is a fantastic place to work for you and your friends.\nWe are a leading job board with thousands of listings today.",
    "Kanes Strawberries",
    False,
)
print("PASS who they are: their own sentence, or nothing")
B = read_demands(
    "Come and pick cherries. You must be physically fit and reliable. Previous orchard experience is an advantage. Must have the right to work in New Zealand."
)
assert [n["must"] for n in B["needs"]] == [True, False]
assert (
    with_ids("a", A)["needs"][0]["id"]
    == with_ids("a", A)["needs"][0]["id"]
    != with_ids("b", A)["needs"][0]["id"]
)
print("PASS what the ad asks for: must, nice and licences apart, not read is never 'asks nothing'")
