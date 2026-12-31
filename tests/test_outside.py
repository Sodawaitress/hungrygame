"""python tests/test_outside.py   no network: the library's answer is made up here"""

import json
import os
import pathlib
import sys
import tempfile

sys.path[:0] = [str(pathlib.Path(__file__).parent.parent / "local")]
import outside
import requests
from fastapi import HTTPException


def event(number, title, start, cancelled=False):
    day = dict(title=title, start=start, end=start, branchLocationId="A", isCancelled=cancelled)
    return dict(id=str(number), definition=day)


def answer(*events):
    entities = dict(events={one["id"]: one for one in events}, locations={"A": {"name": "Hill"}})
    return dict(entities=entities)


def main():
    far = "2999-01-0"
    made_up = answer(
        event(1, "English Club", far + "3T10:00"),
        event(2, "English Club", far + "1T10:00", cancelled=True),
        event(3, "English Club", far + "2T10:00"),
        event(4, "Chess in English", "2001-01-01T10:00"),
        event(5, "Knitting", far + "1T10:00"),
    )
    groups = outside.coming_days(made_up, "town", "english", "2026-12-31T00:00")
    assert len(groups) == 1 and groups[0]["where"] == "Hill"
    assert [day["start"][:10] for day in groups[0]["days"]] == [far + "2", far + "3"]
    assert groups[0]["url"] == "https://town.bibliocommons.com/v2/events/3"
    print("PASS each group once, next days first, nothing cancelled or gone")

    with tempfile.TemporaryDirectory() as folder:
        os.environ["HUNGRY_LIBRARY"] = folder
        assert outside.outside() == dict(days=[], quiet=False, rooms=[], found=[])
        feeds = [dict(library="town", words="english")]
        (pathlib.Path(folder) / "doors.json").write_text(json.dumps(dict(feeds=feeds)))

        def silent(*_):
            raise requests.ConnectionError()

        outside.ask_calendar = silent
        assert outside.outside()["quiet"]
        outside.ask_calendar = lambda *_: made_up
        assert not outside.outside()["quiet"] and len(outside.outside()["days"]) == 1
        print("PASS a silent library says so and is asked again")

        for bad in ("javascript:alert(1)", "", "https://nodot", None):
            try:
                outside.keep_link(dict(url=bad))
                raise AssertionError(bad)
            except HTTPException as error:
                assert error.status_code == 400
        outside.keep_link(dict(url="https://a.example/1", why="好"))
        assert outside.keep_link(dict(url="https://a.example/1", why="b"))[0]["why"] == "b"
        assert len(outside.outside()["found"]) == 1 and outside.outside()["days"]
        assert outside.keep_link(dict(url="https://a.example/1", drop=1)) == []
        print("PASS links I found are kept once, and only real links")


if __name__ == "__main__":
    main()
