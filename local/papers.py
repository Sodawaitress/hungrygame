"""My papers for one job: the letter, the CV, the ad, my notes. They live in a private folder beside this one, never in this repository.
A folder belongs to a job when its ad.md holds the ad's address. frame.json asks what each paragraph has to answer and never writes a sentence for me; my own words go to mine.json, lines I keep from others to
lines.json. polish.json holds small suggestions on what I wrote: one phrase, its change and why. Nothing in it touches my text until I take it."""

import hashlib, html, json, os, pathlib, re, shutil, subprocess, tempfile, threading, time
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

ROOT = pathlib.Path(__file__).parent.parent


def lib():
    return pathlib.Path(os.environ.get("HUNGRY_LIBRARY", ROOT.parent / "career-library"))


CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
NAMES = [
    ("cover-letter", "My letter"),
    ("cv", "My CV"),
    ("投递清单", "Before I send it"),
    ("ad", "The ad"),
    ("过程记录", "How it was made"),
]
api = APIRouter()
one_at_a_time = threading.Lock()
mark = lambda t: hashlib.sha256(t.encode()).hexdigest()[:16]


def pack(url):
    n = re.findall(r"\d{6,}", url)
    key = rf"(?<!\d){n[-1]}(?!\d)" if n else re.escape(url)
    return next(
        (
            d
            for d in sorted((lib() / "applications").glob("*"))
            if len(url) > 9 and (d / "ad.md").exists() and re.search(key, (d / "ad.md").read_text())
        ),
        None,
    )


def folder(name):
    if name == "me" and (lib() / "me" / "dig.json").exists():
        return lib() / "me"
    d = lib() / "applications" / name
    if name != pathlib.Path(name).name or name.startswith(".") or not (d / "ad.md").exists():
        raise HTTPException(404, "no such folder")
    return d


def paper(d, name):
    if name not in [f.name for f in d.glob("*.md")]:
        raise HTTPException(404, "no such paper")
    return d / name


def title(f):
    return next(
        (i, t)
        for i, (k, t) in enumerate(NAMES + [("", f.stem)])
        if (f.stem.lower() == k if k == "ad" else k in f.stem.lower())
    )


def put(f, text):
    """the version before is kept, one for every five minutes of work"""
    if f.exists():
        if f.read_text() == text:
            return
        h = f.parent / ".history"
        h.mkdir(exist_ok=True)
        old = sorted(h.glob("*-" + f.name))
        if not old or time.time() - old[-1].stat().st_mtime > 300:
            shutil.copyfile(f, h / f"{datetime.now():%Y%m%d-%H%M%S}-{f.name}")
    t = f.with_name("." + f.name + ".new")
    t.write_text(text)
    t.replace(f)


def load(d, name):
    return json.loads((d / name).read_text()) if (d / name).exists() else {}


def show(text):
    """markdown -> html; whatever looks like html in the text stays text"""
    import markdown

    t = html.escape(text, quote=False).replace("&gt; ", "> ")
    bold = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    t = re.sub(
        r"\[([^\[\]]*)\]\{\.muted\}", lambda m: f'<span class="muted">{bold(m[1])}</span>', t
    )
    return re.sub(
        r'(href|src)="\s*(?!https?:|mailto:)[^"]*"',
        "",
        markdown.markdown(t, extensions=["tables", "sane_lists"]),
    )


def parts(d):
    return load(d, "frame.json").get("parts") or load(d, "dig.json").get("prompts", [])


def acorns():
    """what I dug up about myself, newest first, in my own words and any language. k says which question of a letter it can answer"""
    d = lib() / "me"
    G = load(d, "dug.json")
    return sorted(
        [
            dict(id=q["id"], k=q["k"], t=G[q["id"]]["text"], at=G[q["id"]]["at"], where=s["name"])
            for s in load(d, "dig.json").get("sites", [])
            for q in s["qs"]
            if q["id"] in G
        ],
        key=lambda a: a["at"],
        reverse=True,
    )


def letter(d):
    return next((f for f in d.glob("*.md") if "cover-letter" in f.stem), None)


def whole(d):
    F, M = load(d, "frame.json"), load(d, "mine.json")
    return (
        "\n\n".join(
            [
                F["head"],
                *[t for p in F["parts"] if (t := (M.get(p["id"]) or {}).get("text", "").strip())],
                F["tail"],
            ]
        )
        + "\n"
    )


def words():
    """everything I wrote myself, in every letter, newest first: my own way of saying things"""
    W = []
    for f in (lib() / "applications").glob("*/mine.json"):
        F = {p["id"]: p for p in load(f.parent, "frame.json").get("parts", [])}
        W += [
            dict(
                dir=f.parent.name, id=i, text=m["text"], at=m["at"], ask=F.get(i, {}).get("ask", i)
            )
            for i, m in load(f.parent, "mine.json").items()
            if m["text"].strip()
        ]
    return sorted(W, key=lambda w: w["at"], reverse=True)


@api.get("/api/words")
def my_words():
    return words()


@api.get("/api/papers")
def papers(url: str):
    from forage import pantry

    d = pack(url)
    if not d:
        return None
    F, M, W, N, L = (
        load(d, "frame.json"),
        load(d, "mine.json"),
        words(),
        load(d, "polish.json"),
        load(lib(), "lines.json"),
    )
    T = load(lib(), "lessons.json")
    K = load(d, "pocket.json")
    D = T.get("drills", {})
    return dict(
        dir=d.name,
        papers=[dict(name=f.name, title=title(f)[1]) for f in sorted(d.glob("*.md"), key=title)],
        parts=[
            dict(
                p,
                mine=(M.get(p["id"]) or {}).get("text"),
                before=[w["text"] for w in W if w["id"] == p["id"] and w["dir"] != d.name][:3],
                notes=N.get(p["id"], []),
                kept=L.get(p["id"], []),
                drill=D.get(p["id"]),
                pocket=K.get(p["id"], []),
            )
            for p in F.get("parts", [])
        ],
        acorns=acorns(),
        tips=F.get("tips", []),
        lessons=T.get("shelf", []),
        pantry=pantry(),
        say=F.get("say"),
    )


@api.get("/api/me")
def about_me():
    """my own ground: places in my life with small questions, and the few lines I introduce myself with"""
    from forage import pantry

    d = lib() / "me"
    F, G, M, K, N, L = (
        *(load(d, n) for n in ("dig.json", "dug.json", "mine.json", "pocket.json", "polish.json")),
        load(lib(), "lines.json"),
    )
    if not F:
        return None
    seen = [s for s in F["sites"] if s["clue"]]
    P = F["prompts"]
    return dict(
        dir="me",
        papers=[],
        acorns=acorns(),
        pantry=pantry(),
        sites=[
            dict(s, qs=[dict(q, text=(G.get(q["id"]) or {}).get("text")) for q in s["qs"]])
            for s in F["sites"]
        ],
        parts=[
            dict(
                p,
                need=[],
                steps=[],
                voices=[],
                before=[],
                facts=[s["clue"] for s in seen[i :: len(P)]],
                mine=(M.get(p["id"]) or {}).get("text"),
                notes=N.get(p["id"], []),
                kept=L.get(p["id"], []),
                pocket=K.get(p["id"], []),
                max=300,
            )
            for i, p in enumerate(P)
        ],
    )


@api.put("/api/dig")
def dig(b: dict):
    i, t = b.get("id"), b.get("text")
    d = lib() / "me"
    if (
        i not in [q["id"] for s in load(d, "dig.json").get("sites", []) for q in s["qs"]]
        or not isinstance(t, str)
        or len(t) > 5000
    ):
        raise HTTPException(400, "send one answer")
    with one_at_a_time:
        G = load(d, "dug.json")
        G.pop(i, None)
        if t.strip():
            G[i] = dict(text=t.strip(), at=f"{datetime.now():%F %H:%M:%S.%f}")
        put(d / "dug.json", json.dumps(G, ensure_ascii=False, indent=1))
    return acorns()


@api.get("/api/paper")
def read(dir: str, name: str):
    t = paper(folder(dir), name).read_text()
    return dict(text=t, html=show(t), mark=mark(t))


@api.put("/api/paper")
def write(b: dict):
    f = paper(folder(str(b.get("dir"))), str(b.get("name")))
    if not isinstance(b.get("text"), str) or not b["text"].strip() or len(b["text"]) > 200000:
        raise HTTPException(400, "send the text")
    with one_at_a_time:
        if mark(f.read_text()) != b.get("mark"):
            raise HTTPException(409, "this paper changed somewhere else")
        put(f, b["text"])
    return dict(html=show(b["text"]), mark=mark(b["text"]))


@api.put("/api/part")
def part(b: dict):
    d = folder(str(b.get("dir")))
    ids = [p["id"] for p in parts(d)]
    if b.get("id") not in ids or not isinstance(b.get("text"), str) or len(b["text"]) > 5000:
        raise HTTPException(400, "send one part")
    with one_at_a_time:
        M = load(d, "mine.json")
        M[b["id"]] = dict(text=b["text"], at=f"{datetime.now():%F %H:%M}")
        put(d / "mine.json", json.dumps(M, ensure_ascii=False, indent=1))
        f = letter(d)
        f and put(f, whole(d))
    return dict(words=len(b["text"].split()))


@api.put("/api/line")
def line(b: dict):
    """a line I like from somebody else, kept for every letter with the same question"""
    i, t = b.get("id"), b.get("text")
    if (
        not isinstance(i, str)
        or not re.fullmatch(r"[a-z]{1,20}", i)
        or not isinstance(t, str)
        or not 0 < len(t.strip()) <= 600
    ):
        raise HTTPException(400, "send one line")
    with one_at_a_time:
        L = load(lib(), "lines.json")
        K = [x for x in L.get(i, []) if x != t.strip()]
        L[i] = K if b.get("drop") else [*K, t.strip()]
        put(lib() / "lines.json", json.dumps(L, ensure_ascii=False, indent=1))
    return L[i]


@api.put("/api/pocket")
def pocket(b: dict):
    """what I picked up at one question of one letter: add some, or put one back"""
    d = folder(str(b.get("dir")))
    i, A, x = b.get("id"), b.get("add") or [], b.get("drop")
    if (
        i not in [p["id"] for p in parts(d)]
        or not isinstance(A, list)
        or len(A) > 60
        or not all(isinstance(a, str) and 0 < len(a) <= 5100 for a in A)
    ):
        raise HTTPException(400, "send what I picked up")
    with one_at_a_time:
        K = load(d, "pocket.json")
        K[i] = [k for k in dict.fromkeys([*K.get(i, []), *A]) if k != x][:200]
        put(d / "pocket.json", json.dumps(K, ensure_ascii=False, indent=1))
    return K[i]


@api.post("/api/pdf")
def pdf(b: dict):
    import pypdf

    f = paper(folder(str(b.get("dir"))), str(b.get("name")))
    css = lib() / "build" / "style.css"
    out = f.with_suffix(".pdf")
    text = re.sub(r"(github\.com/\S+ · linkedin[^\n]*)\n", r"\1\n\n", f.read_text())
    with one_at_a_time, tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "p.html"
        made = pathlib.Path(t) / "p.pdf"
        p.write_text(
            f"<!doctype html><meta charset=utf-8><title>{html.escape(f.stem)}</title><style>{css.read_text() if css.exists() else ''}</style>"
            + show(text)
        )
        try:
            subprocess.run(
                [
                    CHROME,
                    "--headless",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--user-data-dir={t}/c",
                    f"--print-to-pdf={made}",
                    p.as_uri(),
                ],
                capture_output=True,
                timeout=50,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise HTTPException(500, "Chrome did not make the PDF") from e
        if not made.exists():
            raise HTTPException(500, "Chrome did not make the PDF")
        n = len(pypdf.PdfReader(made).pages)
        shutil.move(made, out)
    return dict(
        pages=n, limit=1 if "cover-letter" in f.stem else 2 if "cv" in f.stem.lower() else 99
    )


@api.get("/papers/{dir}/{name}.pdf")
def open_pdf(dir: str, name: str):
    f = paper(folder(dir), name + ".md").with_suffix(".pdf")
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(
        f,
        media_type="application/pdf",
        content_disposition_type="inline",
        filename=f.name,
        headers={"Cache-Control": "no-store"},
    )
