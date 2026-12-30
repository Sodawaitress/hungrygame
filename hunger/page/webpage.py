"""web/ (small files) + the day's data -> one page. And back: the data out of a finished page."""

import json
import re

from hunger.paths import ROOT

WEB = ROOT / "web"
DATA_TAG = re.compile(r'<script type="application/json" id="data">(.*?)</script>', re.S)


def join_page(data):
    """web/page.html with every style, picture and script put in, in the order web/parts.json gives"""
    parts = json.loads((WEB / "parts.json").read_text())

    def join(folder, ending):
        files = [WEB / folder / f"{name}.{ending}" for name in parts[folder]]
        return "\n".join(f.read_text() for f in files)

    inside = {
        "styles": join("styles", "css"),
        "pictures": (WEB / "pictures.svg").read_text(),
        "scripts": "{\n" + join("scripts", "js") + "}",
        "data": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
    }
    return re.sub(
        r"<!--(styles|pictures|data|scripts)-->",
        lambda mark: inside[mark[1]],
        (WEB / "page.html").read_text(),
    )


def read_data(page):
    found = DATA_TAG.search(page)
    if not found:
        raise ValueError("no data in this page")
    return json.loads(found[1])
