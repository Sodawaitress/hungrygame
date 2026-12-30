"""Foraging for a word. I have a hole in my sentence: a Chinese word, or an English one that feels wrong.
Only that word leaves this computer, never my sentence. What comes back is real people's sentences with a link, in alphabetical or source order: nothing here ranks, recommends or writes.
A word I take home goes to pantry.json in my private folder, with where I met it and what I did with it."""

import html, json, re, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import quote
import requests
from fastapi import APIRouter, HTTPException
from papers import lib, load, put, one_at_a_time, ROOT

api = APIRouter()
HAN = re.compile(r"[\u3400-\u9fff]")
CACHE = ROOT / ".cache/tastes.json"
cache_lock = threading.Lock()
WIKT, TATO = "https://en.wiktionary.org/w/api.php", "https://api.tatoeba.org/unstable/sentences"
turn, rest = threading.Lock(), {"at": 0.0}


def get(url, **p):
    if (
        "wiki" in url
    ):  # Wikimedia is shared by everyone: one question at a time, a pause between, and quiet when it says so
        with turn:
            if rest["at"] - time.time() > 3:
                raise requests.RequestException("resting")
            time.sleep(max(0, rest["at"] - time.time()))
            r = ask_site(url, p)
            rest["at"] = time.time() + (
                max(30, int(re.sub(r"\D", "", r.headers.get("retry-after", "")) or 60))
                if r.status_code == 429
                else 1
            )
    else:
        r = ask_site(url, p)
    r.raise_for_status()
    return r.json()


def ask_site(url, p):
    return requests.get(
        url, params=p, timeout=12, headers={"User-Agent": "word-notebook/0.1 (personal use)"}
    )


def safe(f, *a):
    """one quiet source never spoils the others; None means it did not answer"""
    try:
        return f(*a)
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None


def clean(w):
    w = re.sub(r"\s+", " ", w or "").strip()
    if (
        not w
        or len(w) > 40
        or len(w.split()) > 4
        or not re.fullmatch(r"[\w\s'’\-]+", w)
        or re.search(r"\d|_", w)
    ):
        raise HTTPException(400, "one word, or a very short phrase")
    return w


def forms(w):
    """crouch -> crouch, crouched, crouching; not Crouch, that is somebody's name"""
    w = w.lower()
    if " " in w or len(w) < 4:
        return re.compile(rf"(?<![\w-]){re.escape(w)}(?!\w)")
    s = w[:-1] if w[-1] in "ey" else w
    return re.compile(
        rf"\b{re.escape(s)}(?:e|y|ie)?(?:s|es|d|ed|ing|r|er|ly|{re.escape(w[-1])}(?:ed|ing|er))?\b"
    )


def sentence(text, rx):
    """the shortest whole sentence that holds the word"""
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text or "")))
    S = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"'‘])", t)]
    return min((s for s in S if rx.search(s) and 4 <= len(s.split()) <= 45), key=len, default="")


def several(rows, n=3):
    out, seen = [], set()
    for r in rows:
        k = re.sub(r"\W+", " ", r["text"].lower()).strip()
        if r["text"] and k not in seen:
            seen.add(k)
            out.append(r)
    return out[:n]


def extract(title):
    return next(
        iter(
            get(WIKT, action="query", format="json", prop="extracts", explaintext=1, titles=title)[
                "query"
            ]["pages"].values()
        )
    ).get("extract", "")


# ---- which words live near this hole
def across(w):
    """English entries whose own page gives this Chinese word as a translation, in either script"""
    t = next(
        iter(
            get(
                WIKT,
                action="query",
                format="json",
                prop="revisions",
                rvprop="content",
                rvslots="main",
                titles=w,
            )["query"]["pages"].values()
        )
    )
    t = t["revisions"][0]["slots"]["main"]["*"] if "revisions" in t else ""
    both = list(
        dict.fromkeys(
            [
                w,
                *re.findall(r"\{\{zh-see\|([\u3400-\u9fff]+)", t),
                *re.findall(r"\{\{zh-forms\|s=([\u3400-\u9fff]+)", t),
            ]
        )
    )[:3]
    return [
        r["title"]
        for r in get(
            WIKT,
            action="query",
            format="json",
            list="search",
            srlimit=16,
            srsearch=f'incategory:"English lemmas" insource:/\\|(cmn|zh)\\|({"|".join(both)})[|}}]/',
        )["query"]["search"]
    ]


def near(w):
    return [x["word"] for x in get("https://api.datamuse.com/words", rel_syn=w, max=14)] or [
        x["word"] for x in get("https://api.datamuse.com/words", ml=w, max=14)
    ]


def pairs(w):
    o = [
        dict(
            zh=x["text"],
            en=x["translations"][0]["text"],
            url=f"https://tatoeba.org/en/sentences/show/{x['id']}",
        )
        for x in get(
            TATO,
            **{
                "lang": "cmn",
                "q": w,
                "trans:lang": "eng",
                "trans:is_direct": "yes",
                "sort": "relevance",
                "limit": 12,
            },
        )["data"]
        if x["translations"] and w in x["text"]
    ]
    return sorted(o, key=lambda x: abs(len(x["zh"]) - 12))[:4]


# ---- one word in four mouths
def stories(w, rx):
    return several(
        [
            dict(
                who=re.sub(r"/.*", "", x["title"]),
                text="… "
                + re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x["snippet"]))).strip()
                + " …",
                url="https://en.wikisource.org/wiki/" + quote(x["title"].replace(" ", "_")),
            )
            for x in get(
                "https://en.wikisource.org/w/api.php",
                action="query",
                format="json",
                list="search",
                srlimit=50,
                srsearch=f'{w if " " not in w else chr(34) + w + chr(34)} said eyes -intitle:"{w}" -intitle:dictionary -intitle:encyclopædia -intitle:encyclopaedia',
            )["query"]["search"]
            if rx.search(b := re.sub(r"<[^>]+>", "", x["snippet"]))
            and not re.search(r"\. \.|\d{3}|[A-Z]{4}", b)
        ]
    )


def science(w, rx):
    def whole(i):
        return " ".join(t for _, t in sorted((p, t) for t, P in (i or {}).items() for p in P))

    return several(
        [
            dict(
                who=x["title"],
                text=sentence(whole(x["abstract_inverted_index"]), rx),
                url=x["doi"] or x["id"],
            )
            for x in get(
                "https://api.openalex.org/works",
                **{
                    "per-page": 25,
                    "select": "id,title,doi,abstract_inverted_index",
                    "filter": f'abstract.search:"{w}",language:en,primary_topic.field.id:11|13|19|23',
                    "sort": "relevance_score:desc",
                },
            )["results"]
            if x["title"]
        ]
    )


def aotearoa(w, rx):
    return several(
        [
            dict(
                who=x["display_content_partner"] or "New Zealand",
                text=sentence(x["description"], rx),
                url=x["landing_url"],
            )
            for x in get(
                "https://api.digitalnz.org/records.json",
                per_page=60,
                fields="description,display_content_partner,landing_url",
                text=f'"{w}"',
                **{"without[category][]": "Newspapers"},
            )["search"]["results"]
            if (x["landing_url"] or "").startswith("http")
        ]
    )


def talk(w, rx):
    return several(
        [
            dict(
                who="Everyday English",
                text=x["text"],
                url=f"https://tatoeba.org/en/sentences/show/{x['id']}",
            )
            for x in sorted(
                get(TATO, lang="eng", q=f'"{w}"' if " " in w else w, sort="relevance", limit=40)[
                    "data"
                ],
                key=lambda x: abs(len(x["text"].split()) - 11),
            )
            if rx.search(x["text"])
        ]
    )


def origin(w):
    """where the word comes from, one line, and what it says it means"""
    t = extract(w.lower())
    i = t.find("== English ==")
    t = re.split(r"\n== [^=]", t[i + 5 :])[0] if i >= 0 else ""
    m = re.search(r"=== Etymology[^\n]*===\s*\n+([^\n=][^\n]+)", t)
    come = (
        re.split(r",? from Proto-|, ultimately|\. (?=[A-Z])", re.sub(r"[\s\u200e]+", " ", m[1]))[0][
            :240
        ]
        if m
        else ""
    )
    k = re.search(
        r"\n=+ (Noun|Verb|Adjective|Adverb|Interjection|Preposition|Phrase|Prepositional phrase) =+\n+[^\n]*\n+(.*?)(?=\n=|\Z)",
        t,
        re.S,
    )
    d = [
        x
        for x in (k[2].split("\n") if k else [])
        if len(x) > 14
        and not re.match(
            r"(Synonym|Antonym|Coordinate|Hyponym|Hypernym|Near-|Alternative|Usage|\d{4})", x
        )
    ]
    return dict(
        from_=come,
        means=d[:2],
        url="https://en.wiktionary.org/wiki/" + quote(w.lower().replace(" ", "_")),
    )


def remembered(k, make):
    with cache_lock:
        C = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if k in C:
        return C[k]
    v = make()
    if v.pop("whole"):  # something did not answer: ask again next time
        with cache_lock:
            C = json.loads(CACHE.read_text()) if CACHE.exists() else {}
            C[k] = v
            CACHE.parent.mkdir(exist_ok=True)
            t = CACHE.with_suffix(".new")
            t.write_text(json.dumps(C, ensure_ascii=False))
            t.replace(CACHE)
    return v


@api.get("/api/find")
def find(w: str):
    w = clean(w)

    def make():
        with ThreadPoolExecutor(2) as ex:
            a = ex.submit(safe, across if HAN.search(w) else near, w)
            b = ex.submit(safe, pairs, w) if HAN.search(w) else None
            a, b = a.result(), b.result() if b else []
        return dict(
            words=sorted(
                {x for x in a or [] if x.lower() != w.lower() and not x.startswith("-")},
                key=str.lower,
            ),
            pairs=b or [],
            whole=a is not None and b is not None,
        )

    return remembered("find|" + w, make)


MOUTHS = {"stories": stories, "science": science, "aotearoa": aotearoa, "talk": talk}


@api.get("/api/taste")
def taste(w: str, part: str):
    """one source at a time, so a slow one does not hold the others"""
    w = clean(w)
    if HAN.search(w) or part not in {"origin", *MOUTHS}:
        raise HTTPException(400, "an English word, and one source")

    def make():
        if part == "origin":
            o = safe(origin, w)
            return (
                dict(come=o["from_"], means=o["means"], url=o["url"], whole=True)
                if o
                else dict(quiet=True, whole=False)
            )
        r = safe(MOUTHS[part], w, forms(w))
        return dict(lines=r or [], quiet=r is None, whole=r is not None)

    return remembered(f"{part}|{w.lower()}", make)


# ---- what I took home
def used(word):
    """every sentence in my letters that holds it now"""
    rx, o = forms(word), []
    for f in sorted((lib() / "applications").glob("*/mine.json")):
        for m in json.loads(f.read_text()).values():
            o += [
                s.strip()
                for s in re.split(r"(?<=[.!?。！？])\s*|\n+", m["text"])
                if s and rx.search(s)
            ]
    return list(dict.fromkeys(o))


def pantry():
    return [
        dict(x, used=used(x["word"]))
        for x in sorted(
            load(lib(), "pantry.json").get("words", []), key=lambda x: x["at"], reverse=True
        )
    ]


@api.get("/api/pantry")
def my_pantry():
    return pantry()


@api.put("/api/pantry")
def keep(b: dict):
    w = clean(b.get("word") if isinstance(b.get("word"), str) else "")
    s = lambda k, n: b[k].strip()[:n] if isinstance(b.get(k), str) else ""
    m = b.get("met") if isinstance(b.get("met"), dict) else {}
    met = (
        {k: str(m.get(k) or "")[:500] for k in ("who", "text", "url")}
        if str(m.get("url", "")).startswith("https://")
        or str(m.get("url", "")).startswith("http://")
        else None
    )
    with one_at_a_time:
        L = load(lib(), "pantry.json").get("words", [])
        old = next((x for x in L if x["word"].lower() == w.lower()), {})
        L = [x for x in L if x is not old]
        if not b.get("drop"):
            L.append(
                dict(
                    word=w,
                    hole=s("hole", 40) or old.get("hole", ""),
                    why=s("why", 300) or old.get("why", ""),
                    met=met or old.get("met"),
                    at=f"{datetime.now():%F %H:%M:%S}",
                )
            )
        put(lib() / "pantry.json", json.dumps(dict(words=L), ensure_ascii=False, indent=1))
    return pantry()
