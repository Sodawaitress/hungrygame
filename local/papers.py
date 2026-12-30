"""My papers for one job: the letter, the CV, the ad, my notes. They live in a private folder beside this one, never in this repository.
A folder belongs to a job when its ad.md holds the ad's address. frame.json asks what each paragraph has to answer and never writes a sentence for me; my own words go to mine.json, lines I keep from others to
lines.json. polish.json holds small suggestions on what I wrote: one phrase, its change and why. Nothing in it touches my text until I take it."""

import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

ROOT = pathlib.Path(__file__).parent.parent


def library():
    return pathlib.Path(os.environ.get("HUNGRY_LIBRARY", ROOT.parent / "career-library"))


CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
TITLES = [
    ("cover-letter", "My letter"),
    ("cv", "My CV"),
    ("投递清单", "Before I send it"),
    ("ad", "The ad"),
    ("过程记录", "How it was made"),
]
api = APIRouter()
one_at_a_time = threading.Lock()


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def folder_for_ad(url):
    numbers = re.findall(r"\d{6,}", url)
    pattern = rf"(?<!\d){numbers[-1]}(?!\d)" if numbers else re.escape(url)
    return next(
        (
            folder
            for folder in sorted((library() / "applications").glob("*"))
            if len(url) > 9
            and (folder / "ad.md").exists()
            and re.search(pattern, (folder / "ad.md").read_text())
        ),
        None,
    )


def checked_folder(name):
    if name == "me" and (library() / "me" / "dig.json").exists():
        return library() / "me"
    where = library() / "applications" / name
    if name != pathlib.Path(name).name or name.startswith(".") or not (where / "ad.md").exists():
        raise HTTPException(404, "no such folder")
    return where


def checked_paper(where, name):
    if name not in [file.name for file in where.glob("*.md")]:
        raise HTTPException(404, "no such paper")
    return where / name


def title_of(file):
    return next(
        (order, name)
        for order, (word, name) in enumerate(TITLES + [("", file.stem)])
        if (file.stem.lower() == word if word == "ad" else word in file.stem.lower())
    )


def save_with_history(file, text):
    """the version before is kept, one for every five minutes of work"""
    if file.exists():
        if file.read_text() == text:
            return
        history = file.parent / ".history"
        history.mkdir(exist_ok=True)
        versions = sorted(history.glob("*-" + file.name))
        if not versions or time.time() - versions[-1].stat().st_mtime > 300:
            shutil.copyfile(file, history / f"{datetime.now():%Y%m%d-%H%M%S}-{file.name}")
    half = file.with_name("." + file.name + ".new")
    half.write_text(text)
    half.replace(file)


def read_json_in(where, name):
    return json.loads((where / name).read_text()) if (where / name).exists() else {}


def to_html(text):
    """markdown -> html; whatever looks like html in the text stays text"""
    import markdown

    page = html.escape(text, quote=False).replace("&gt; ", "> ")

    def with_bold(text):
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    page = re.sub(
        r"\[([^\[\]]*)\]\{\.muted\}",
        lambda found: f'<span class="muted">{with_bold(found[1])}</span>',
        page,
    )
    return re.sub(
        r'(href|src)="\s*(?!https?:|mailto:)[^"]*"',
        "",
        markdown.markdown(page, extensions=["tables", "sane_lists"]),
    )


def questions_in(where):
    return read_json_in(where, "frame.json").get("parts") or read_json_in(where, "dig.json").get(
        "prompts", []
    )


def my_acorns():
    """what I dug up about myself, newest first, in my own words and any language. k says which question of a letter it can answer"""
    me = library() / "me"
    answers = read_json_in(me, "dug.json")
    return sorted(
        [
            dict(
                id=question["id"],
                k=question["k"],
                t=answers[question["id"]]["text"],
                at=answers[question["id"]]["at"],
                where=site["name"],
            )
            for site in read_json_in(me, "dig.json").get("sites", [])
            for question in site["qs"]
            if question["id"] in answers
        ],
        key=lambda acorn: acorn["at"],
        reverse=True,
    )


def letter_file(where):
    return next((file for file in where.glob("*.md") if "cover-letter" in file.stem), None)


def whole_letter(where):
    frame, mine = read_json_in(where, "frame.json"), read_json_in(where, "mine.json")
    return (
        "\n\n".join(
            [
                frame["head"],
                *[
                    text
                    for part in frame["parts"]
                    if (text := (mine.get(part["id"]) or {}).get("text", "").strip())
                ],
                frame["tail"],
            ]
        )
        + "\n"
    )


def my_words_so_far():
    """everything I wrote myself, in every letter, newest first: my own way of saying things"""
    found = []
    for file in (library() / "applications").glob("*/mine.json"):
        questions = {
            part["id"]: part for part in read_json_in(file.parent, "frame.json").get("parts", [])
        }
        found += [
            dict(
                dir=file.parent.name,
                id=part_id,
                text=written["text"],
                at=written["at"],
                ask=questions.get(part_id, {}).get("ask", part_id),
            )
            for part_id, written in read_json_in(file.parent, "mine.json").items()
            if written["text"].strip()
        ]
    return sorted(found, key=lambda entry: entry["at"], reverse=True)


@api.get("/api/words")
def my_words():
    return my_words_so_far()


@api.get("/api/papers")
def papers(url: str):
    from forage import pantry_words

    where = folder_for_ad(url)
    if not where:
        return None
    frame, mine, written, notes, kept_lines = (
        read_json_in(where, "frame.json"),
        read_json_in(where, "mine.json"),
        my_words_so_far(),
        read_json_in(where, "polish.json"),
        read_json_in(library(), "lines.json"),
    )
    lessons = read_json_in(library(), "lessons.json")
    pockets = read_json_in(where, "pocket.json")
    drills = lessons.get("drills", {})
    return dict(
        dir=where.name,
        papers=[
            dict(name=file.name, title=title_of(file)[1])
            for file in sorted(where.glob("*.md"), key=title_of)
        ],
        parts=[
            dict(
                part,
                mine=(mine.get(part["id"]) or {}).get("text"),
                before=[
                    entry["text"]
                    for entry in written
                    if entry["id"] == part["id"] and entry["dir"] != where.name
                ][:3],
                notes=notes.get(part["id"], []),
                kept=kept_lines.get(part["id"], []),
                drill=drills.get(part["id"]),
                pocket=pockets.get(part["id"], []),
            )
            for part in frame.get("parts", [])
        ],
        acorns=my_acorns(),
        tips=frame.get("tips", []),
        lessons=lessons.get("shelf", []),
        pantry=pantry_words(),
        say=frame.get("say"),
    )


@api.get("/api/me")
def about_me():
    """my own ground: places in my life with small questions, and the few lines I introduce myself with"""
    from forage import pantry_words

    me = library() / "me"
    dig_file, answers, mine, pockets, notes, kept_lines = (
        *(
            read_json_in(me, name)
            for name in ("dig.json", "dug.json", "mine.json", "pocket.json", "polish.json")
        ),
        read_json_in(library(), "lines.json"),
    )
    if not dig_file:
        return None
    with_clue = [site for site in dig_file["sites"] if site["clue"]]
    prompts = dig_file["prompts"]
    return dict(
        dir="me",
        papers=[],
        acorns=my_acorns(),
        pantry=pantry_words(),
        sites=[
            dict(
                site,
                qs=[
                    dict(question, text=(answers.get(question["id"]) or {}).get("text"))
                    for question in site["qs"]
                ],
            )
            for site in dig_file["sites"]
        ],
        parts=[
            dict(
                prompt,
                need=[],
                steps=[],
                voices=[],
                before=[],
                facts=[site["clue"] for site in with_clue[index :: len(prompts)]],
                mine=(mine.get(prompt["id"]) or {}).get("text"),
                notes=notes.get(prompt["id"], []),
                kept=kept_lines.get(prompt["id"], []),
                pocket=pockets.get(prompt["id"], []),
                max=300,
            )
            for index, prompt in enumerate(prompts)
        ],
    )


@api.put("/api/dig")
def save_dig(body: dict):
    question_id, text = body.get("id"), body.get("text")
    me = library() / "me"
    if (
        question_id
        not in [
            question["id"]
            for site in read_json_in(me, "dig.json").get("sites", [])
            for question in site["qs"]
        ]
        or not isinstance(text, str)
        or len(text) > 5000
    ):
        raise HTTPException(400, "send one answer")
    with one_at_a_time:
        answers = read_json_in(me, "dug.json")
        answers.pop(question_id, None)
        if text.strip():
            answers[question_id] = dict(text=text.strip(), at=f"{datetime.now():%F %H:%M:%S.%f}")
        save_with_history(me / "dug.json", json.dumps(answers, ensure_ascii=False, indent=1))
    return my_acorns()


@api.get("/api/paper")
def read_paper(dir: str, name: str):
    text = checked_paper(checked_folder(dir), name).read_text()
    return dict(text=text, html=to_html(text), mark=fingerprint(text))


@api.put("/api/paper")
def save_paper(body: dict):
    file = checked_paper(checked_folder(str(body.get("dir"))), str(body.get("name")))
    if (
        not isinstance(body.get("text"), str)
        or not body["text"].strip()
        or len(body["text"]) > 200000
    ):
        raise HTTPException(400, "send the text")
    with one_at_a_time:
        if fingerprint(file.read_text()) != body.get("mark"):
            raise HTTPException(409, "this paper changed somewhere else")
        save_with_history(file, body["text"])
    return dict(html=to_html(body["text"]), mark=fingerprint(body["text"]))


@api.put("/api/part")
def save_part(body: dict):
    where = checked_folder(str(body.get("dir")))
    ids = [question["id"] for question in questions_in(where)]
    if (
        body.get("id") not in ids
        or not isinstance(body.get("text"), str)
        or len(body["text"]) > 5000
    ):
        raise HTTPException(400, "send one part")
    with one_at_a_time:
        mine = read_json_in(where, "mine.json")
        mine[body["id"]] = dict(text=body["text"], at=f"{datetime.now():%F %H:%M}")
        save_with_history(where / "mine.json", json.dumps(mine, ensure_ascii=False, indent=1))
        file = letter_file(where)
        file and save_with_history(file, whole_letter(where))
    return dict(words=len(body["text"].split()))


@api.put("/api/line")
def save_line(body: dict):
    """a line I like from somebody else, kept for every letter with the same question"""
    question_id, text = body.get("id"), body.get("text")
    if (
        not isinstance(question_id, str)
        or not re.fullmatch(r"[a-z]{1,20}", question_id)
        or not isinstance(text, str)
        or not 0 < len(text.strip()) <= 600
    ):
        raise HTTPException(400, "send one line")
    with one_at_a_time:
        all_lines = read_json_in(library(), "lines.json")
        kept = [other for other in all_lines.get(question_id, []) if other != text.strip()]
        all_lines[question_id] = kept if body.get("drop") else [*kept, text.strip()]
        save_with_history(
            library() / "lines.json", json.dumps(all_lines, ensure_ascii=False, indent=1)
        )
    return all_lines[question_id]


@api.put("/api/pocket")
def save_pocket(body: dict):
    """what I picked up at one question of one letter: add some, or put one back"""
    where = checked_folder(str(body.get("dir")))
    question_id, added, dropped = body.get("id"), body.get("add") or [], body.get("drop")
    if (
        question_id not in [question["id"] for question in questions_in(where)]
        or not isinstance(added, list)
        or len(added) > 60
        or not all(isinstance(thing, str) and 0 < len(thing) <= 5100 for thing in added)
    ):
        raise HTTPException(400, "send what I picked up")
    with one_at_a_time:
        pockets = read_json_in(where, "pocket.json")
        pockets[question_id] = [
            thing
            for thing in dict.fromkeys([*pockets.get(question_id, []), *added])
            if thing != dropped
        ][:200]
        save_with_history(where / "pocket.json", json.dumps(pockets, ensure_ascii=False, indent=1))
    return pockets[question_id]


@api.post("/api/pdf")
def make_pdf(body: dict):
    import pypdf

    file = checked_paper(checked_folder(str(body.get("dir"))), str(body.get("name")))
    css = library() / "build" / "style.css"
    out = file.with_suffix(".pdf")
    text = re.sub(r"(github\.com/\S+ · linkedin[^\n]*)\n", r"\1\n\n", file.read_text())
    with one_at_a_time, tempfile.TemporaryDirectory() as folder:
        page = pathlib.Path(folder) / "p.html"
        made = pathlib.Path(folder) / "p.pdf"
        page.write_text(
            f"<!doctype html><meta charset=utf-8><title>{html.escape(file.stem)}</title><style>{css.read_text() if css.exists() else ''}</style>"
            + to_html(text)
        )
        try:
            subprocess.run(
                [
                    CHROME,
                    "--headless",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={folder}/c",
                    f"--print-to-pdf={made}",
                    page.as_uri(),
                ],
                capture_output=True,
                timeout=50,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise HTTPException(500, "Chrome did not make the PDF") from error
        if not made.exists():
            raise HTTPException(500, "Chrome did not make the PDF")
        pages = len(pypdf.PdfReader(made).pages)
        shutil.move(made, out)
    return dict(
        pages=pages,
        limit=1 if "cover-letter" in file.stem else 2 if "cv" in file.stem.lower() else 99,
    )


@api.get("/papers/{dir}/{name}.pdf")
def open_pdf(dir: str, name: str):
    file = checked_paper(checked_folder(dir), name + ".md").with_suffix(".pdf")
    if not file.exists():
        raise HTTPException(404)
    return FileResponse(
        file,
        media_type="application/pdf",
        content_disposition_type="inline",
        filename=file.name,
        headers={"Cache-Control": "no-store"},
    )
