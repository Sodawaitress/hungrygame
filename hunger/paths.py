"""Where things are, and what day it is. Tests point these somewhere else through the XD_ names."""

import datetime as dt
import json
import os
import pathlib
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).parent.parent
DATA = pathlib.Path(os.environ.get("XD_DATA", ROOT / "data"))
# the full text of each ad, for the writer; never committed
ADS = pathlib.Path(os.environ.get("XD_ADS", ROOT / ".cache/ads.json"))


def today():
    """the day in New Zealand, as 2026-12-30"""
    return (
        os.environ.get("XD_TODAY")
        or dt.datetime.now(ZoneInfo("Pacific/Auckland")).date().isoformat()
    )


def read_json(path):
    """what a file holds; {} when it is not there yet"""
    return json.loads(path.read_text()) if path.exists() else {}


def write_json(path, value):
    """all of it or nothing: a stop halfway never leaves half a file"""
    half = path.with_suffix(".tmp")
    half.write_text(json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True))
    half.replace(path)
