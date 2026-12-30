"""Foraging for a word. I have a hole in my sentence: a Chinese word, or an English one that feels wrong.
Only that word leaves this computer, never my sentence. What comes back is real people's sentences with a link, in alphabetical or source order: nothing here ranks, recommends or writes.
A word I take home goes to pantry.json in my private folder, with where I met it and what I did with it."""

import html
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import quote

import requests
from fastapi import APIRouter, HTTPException
from papers import ROOT, library, one_at_a_time, read_json_in, save_with_history

api = APIRouter()
CHINESE = re.compile(r"[\u3400-\u9fff]")
KEPT_ANSWERS = ROOT / ".cache/tastes.json"
cache_lock = threading.Lock()
WIKTIONARY, TATOEBA = (
    "https://en.wiktionary.org/w/api.php",
    "https://api.tatoeba.org/unstable/sentences",
)
wiki_turn, wiki_rest = threading.Lock(), {"at": 0.0}


def ask_politely(url, **params):
    if (
        "wiki" in url
    ):  # Wikimedia is shared by everyone: one question at a time, a pause between, and quiet when it says so
        with wiki_turn:
            if wiki_rest["at"] - time.time() > 3:
                raise requests.RequestException("resting")
            time.sleep(max(0, wiki_rest["at"] - time.time()))
            reply = ask_site(url, params)
            wiki_rest["at"] = time.time() + (
                max(30, int(re.sub(r"\D", "", reply.headers.get("retry-after", "")) or 60))
                if reply.status_code == 429
                else 1
            )
    else:
        reply = ask_site(url, params)
    reply.raise_for_status()
    return reply.json()


def ask_site(url, params):
    return requests.get(
        url, params=params, timeout=12, headers={"User-Agent": "word-notebook/0.1 (personal use)"}
    )


def or_none(ask, *args):
    """one quiet source never spoils the others; None means it did not answer"""
    try:
        return ask(*args)
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None


def one_word(word):
    word = re.sub(r"\s+", " ", word or "").strip()
    if (
        not word
        or len(word) > 40
        or len(word.split()) > 4
        or not re.fullmatch(r"[\w\s'’\-]+", word)
        or re.search(r"\d|_", word)
    ):
        raise HTTPException(400, "one word, or a very short phrase")
    return word


def word_forms(word):
    """crouch -> crouch, crouched, crouching; not Crouch, that is somebody's name"""
    word = word.lower()
    if " " in word or len(word) < 4:
        return re.compile(rf"(?<![\w-]){re.escape(word)}(?!\w)")
    stem = word[:-1] if word[-1] in "ey" else word
    return re.compile(
        rf"\b{re.escape(stem)}(?:e|y|ie)?(?:s|es|d|ed|ing|r|er|ly|{re.escape(word[-1])}(?:ed|ing|er))?\b"
    )


def shortest_sentence(text, pattern):
    """the shortest whole sentence that holds the word"""
    plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text or "")))
    sentences = [one.strip() for one in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"'‘])", plain)]
    return min(
        (one for one in sentences if pattern.search(one) and 4 <= len(one.split()) <= 45),
        key=len,
        default="",
    )


def first_few(rows, limit=3):
    out, seen = [], set()
    for row in rows:
        key = re.sub(r"\W+", " ", row["text"].lower()).strip()
        if row["text"] and key not in seen:
            seen.add(key)
            out.append(row)
    return out[:limit]


def wiktionary_text(title):
    return next(
        iter(
            ask_politely(
                WIKTIONARY,
                action="query",
                format="json",
                prop="extracts",
                explaintext=1,
                titles=title,
            )["query"]["pages"].values()
        )
    ).get("extract", "")


# ---- which words live near this hole
def english_for(word):
    """English entries whose own page gives this Chinese word as a translation, in either script"""
    page = next(
        iter(
            ask_politely(
                WIKTIONARY,
                action="query",
                format="json",
                prop="revisions",
                rvprop="content",
                rvslots="main",
                titles=word,
            )["query"]["pages"].values()
        )
    )
    page = page["revisions"][0]["slots"]["main"]["*"] if "revisions" in page else ""
    both_scripts = list(
        dict.fromkeys(
            [
                word,
                *re.findall(r"\{\{zh-see\|([\u3400-\u9fff]+)", page),
                *re.findall(r"\{\{zh-forms\|s=([\u3400-\u9fff]+)", page),
            ]
        )
    )[:3]
    return [
        found["title"]
        for found in ask_politely(
            WIKTIONARY,
            action="query",
            format="json",
            list="search",
            srlimit=16,
            srsearch=f'incategory:"English lemmas" insource:/\\|(cmn|zh)\\|({"|".join(both_scripts)})[|}}]/',
        )["query"]["search"]
    ]


def similar_words(word):
    return [
        found["word"]
        for found in ask_politely("https://api.datamuse.com/words", rel_syn=word, max=14)
    ] or [
        found["word"] for found in ask_politely("https://api.datamuse.com/words", ml=word, max=14)
    ]


def translated_pairs(word):
    out = [
        dict(
            zh=found["text"],
            en=found["translations"][0]["text"],
            url=f"https://tatoeba.org/en/sentences/show/{found['id']}",
        )
        for found in ask_politely(
            TATOEBA,
            **{
                "lang": "cmn",
                "q": word,
                "trans:lang": "eng",
                "trans:is_direct": "yes",
                "sort": "relevance",
                "limit": 12,
            },
        )["data"]
        if found["translations"] and word in found["text"]
    ]
    return sorted(out, key=lambda found: abs(len(found["zh"]) - 12))[:4]


# ---- one word in four mouths
def stories(word, pattern):
    return first_few(
        [
            dict(
                who=re.sub(r"/.*", "", found["title"]),
                text="… "
                + re.sub(
                    r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", found["snippet"]))
                ).strip()
                + " …",
                url="https://en.wikisource.org/wiki/" + quote(found["title"].replace(" ", "_")),
            )
            for found in ask_politely(
                "https://en.wikisource.org/w/api.php",
                action="query",
                format="json",
                list="search",
                srlimit=50,
                srsearch=f'{word if " " not in word else chr(34) + word + chr(34)} said eyes -intitle:"{word}" -intitle:dictionary -intitle:encyclopædia -intitle:encyclopaedia',
            )["query"]["search"]
            if pattern.search(snippet := re.sub(r"<[^>]+>", "", found["snippet"]))
            and not re.search(r"\. \.|\d{3}|[A-Z]{4}", snippet)
        ]
    )


def science(word, pattern):
    def whole(index):
        return " ".join(
            word_there
            for _, word_there in sorted(
                (place, word_there)
                for word_there, places in (index or {}).items()
                for place in places
            )
        )

    return first_few(
        [
            dict(
                who=found["title"],
                text=shortest_sentence(whole(found["abstract_inverted_index"]), pattern),
                url=found["doi"] or found["id"],
            )
            for found in ask_politely(
                "https://api.openalex.org/works",
                **{
                    "per-page": 25,
                    "select": "id,title,doi,abstract_inverted_index",
                    "filter": f'abstract.search:"{word}",language:en,primary_topic.field.id:11|13|19|23',
                    "sort": "relevance_score:desc",
                },
            )["results"]
            if found["title"]
        ]
    )


def aotearoa(word, pattern):
    return first_few(
        [
            dict(
                who=found["display_content_partner"] or "New Zealand",
                text=shortest_sentence(found["description"], pattern),
                url=found["landing_url"],
            )
            for found in ask_politely(
                "https://api.digitalnz.org/records.json",
                per_page=60,
                fields="description,display_content_partner,landing_url",
                text=f'"{word}"',
                **{"without[category][]": "Newspapers"},
            )["search"]["results"]
            if (found["landing_url"] or "").startswith("http")
        ]
    )


def talk(word, pattern):
    return first_few(
        [
            dict(
                who="Everyday English",
                text=found["text"],
                url=f"https://tatoeba.org/en/sentences/show/{found['id']}",
            )
            for found in sorted(
                ask_politely(
                    TATOEBA,
                    lang="eng",
                    q=f'"{word}"' if " " in word else word,
                    sort="relevance",
                    limit=40,
                )["data"],
                key=lambda found: abs(len(found["text"].split()) - 11),
            )
            if pattern.search(found["text"])
        ]
    )


def origin(word):
    """where the word comes from, one line, and what it says it means"""
    entry = wiktionary_text(word.lower())
    start = entry.find("== English ==")
    entry = re.split(r"\n== [^=]", entry[start + 5 :])[0] if start >= 0 else ""
    etymology = re.search(r"=== Etymology[^\n]*===\s*\n+([^\n=][^\n]+)", entry)
    come = (
        re.split(
            r",? from Proto-|, ultimately|\. (?=[A-Z])", re.sub(r"[\s\u200e]+", " ", etymology[1])
        )[0][:240]
        if etymology
        else ""
    )
    meaning = re.search(
        r"\n=+ (Noun|Verb|Adjective|Adverb|Interjection|Preposition|Phrase|Prepositional phrase) =+\n+[^\n]*\n+(.*?)(?=\n=|\Z)",
        entry,
        re.S,
    )
    lines = [
        line
        for line in (meaning[2].split("\n") if meaning else [])
        if len(line) > 14
        and not re.match(
            r"(Synonym|Antonym|Coordinate|Hyponym|Hypernym|Near-|Alternative|Usage|\d{4})", line
        )
    ]
    return dict(
        from_=come,
        means=lines[:2],
        url="https://en.wiktionary.org/wiki/" + quote(word.lower().replace(" ", "_")),
    )


def remembered(key, ask):
    with cache_lock:
        kept = json.loads(KEPT_ANSWERS.read_text()) if KEPT_ANSWERS.exists() else {}
    if key in kept:
        return kept[key]
    answer = ask()
    if answer.pop("whole"):  # something did not answer: ask again next time
        with cache_lock:
            kept = json.loads(KEPT_ANSWERS.read_text()) if KEPT_ANSWERS.exists() else {}
            kept[key] = answer
            KEPT_ANSWERS.parent.mkdir(exist_ok=True)
            half = KEPT_ANSWERS.with_suffix(".new")
            half.write_text(json.dumps(kept, ensure_ascii=False))
            half.replace(KEPT_ANSWERS)
    return answer


@api.get("/api/find")
def find(w: str):
    w = one_word(w)

    def make():
        with ThreadPoolExecutor(2) as ex:
            words_job = ex.submit(or_none, english_for if CHINESE.search(w) else similar_words, w)
            pairs_job = ex.submit(or_none, translated_pairs, w) if CHINESE.search(w) else None
            words_job, pairs_job = words_job.result(), pairs_job.result() if pairs_job else []
        return dict(
            words=sorted(
                {
                    found
                    for found in words_job or []
                    if found.lower() != w.lower() and not found.startswith("-")
                },
                key=str.lower,
            ),
            pairs=pairs_job or [],
            whole=words_job is not None and pairs_job is not None,
        )

    return remembered("find|" + w, make)


SOURCES = {"stories": stories, "science": science, "aotearoa": aotearoa, "talk": talk}


@api.get("/api/taste")
def taste(w: str, part: str):
    """one source at a time, so a slow one does not hold the others"""
    w = one_word(w)
    if CHINESE.search(w) or part not in {"origin", *SOURCES}:
        raise HTTPException(400, "an English word, and one source")

    def make():
        if part == "origin":
            came_from = or_none(origin, w)
            return (
                dict(
                    come=came_from["from_"],
                    means=came_from["means"],
                    url=came_from["url"],
                    whole=True,
                )
                if came_from
                else dict(quiet=True, whole=False)
            )
        lines = or_none(SOURCES[part], w, word_forms(w))
        return dict(lines=lines or [], quiet=lines is None, whole=lines is not None)

    return remembered(f"{part}|{w.lower()}", make)


# ---- what I took home
def my_uses_of(word):
    """every sentence in my letters that holds it now"""
    pattern, found = word_forms(word), []
    for file in sorted((library() / "applications").glob("*/mine.json")):
        for part in json.loads(file.read_text()).values():
            found += [
                text.strip()
                for text in re.split(r"(?<=[.!?。！？])\s*|\n+", part["text"])
                if text and pattern.search(text)
            ]
    return list(dict.fromkeys(found))


def pantry_words():
    return [
        dict(entry, used=my_uses_of(entry["word"]))
        for entry in sorted(
            read_json_in(library(), "pantry.json").get("words", []),
            key=lambda entry: entry["at"],
            reverse=True,
        )
    ]


@api.get("/api/pantry")
def my_pantry():
    return pantry_words()


@api.put("/api/pantry")
def keep(body: dict):
    word = one_word(body.get("word") if isinstance(body.get("word"), str) else "")

    def text_of(key, limit):
        return body[key].strip()[:limit] if isinstance(body.get(key), str) else ""

    met_raw = body.get("met") if isinstance(body.get("met"), dict) else {}
    met = (
        {key: str(met_raw.get(key) or "")[:500] for key in ("who", "text", "url")}
        if str(met_raw.get("url", "")).startswith("https://")
        or str(met_raw.get("url", "")).startswith("http://")
        else None
    )
    with one_at_a_time:
        words = read_json_in(library(), "pantry.json").get("words", [])
        before = next((entry for entry in words if entry["word"].lower() == word.lower()), {})
        words = [entry for entry in words if entry is not before]
        if not body.get("drop"):
            words.append(
                dict(
                    word=word,
                    hole=text_of("hole", 40) or before.get("hole", ""),
                    why=text_of("why", 300) or before.get("why", ""),
                    met=met or before.get("met"),
                    at=f"{datetime.now():%F %H:%M:%S}",
                )
            )
        save_with_history(
            library() / "pantry.json", json.dumps(dict(words=words), ensure_ascii=False, indent=1)
        )
    return pantry_words()
