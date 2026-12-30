"""python local/test_forage.py   no network: every outside answer is made up here"""

import json
import os
import pathlib
import sys
import tempfile

sys.path[:0] = [str(pathlib.Path(__file__).parent.parent / d) for d in ("local", "")]
import forage
import requests
from fastapi import HTTPException

from hunger.writing import employer_line as voice


def no(f, *a):
    try:
        f(*a)
    except HTTPException as e:
        return e.status_code == 400


def main():
    sent = []
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        os.environ["HUNGRY_LIBRARY"] = str(t)
        forage.KEPT_ANSWERS = t / "c.json"
        (t / "applications/A").mkdir(parents=True)
        assert (
            no(forage.one_word, "I sat beside the lamp all night")
            and no(forage.one_word, "a@b.nz")
            and no(forage.one_word, "021 555")
            and no(forage.one_word, "")
            and forage.one_word(" out  of place ") == "out of place"
        )
        rx = forage.word_forms("crouch")
        assert (
            rx.search("he crouched")
            and not rx.search("Mr Crouch")
            and forage.word_forms("squat").search("squatting")
            and forage.word_forms("carry").search("carried")
            and not forage.word_forms("glow").search("glowerings")
        )
        print("PASS only a word or a short phrase goes out, and a name is not the word")

        def fake(url, **p):
            sent.append((url, p))
            if "openalex" in url:
                raise requests.ConnectionError()
            return {"data": [{"id": 1, "text": "She crouched low in the long wet grass."}]}

        forage.ask_politely = fake
        a = forage.taste("crouch", "talk")
        b = forage.taste("crouch", "science")
        forage.taste("crouch", "talk")
        forage.taste("crouch", "science")
        assert (
            a["lines"][0]["text"].startswith("She crouched")
            and b["quiet"]
            and not b["lines"]
            and len(sent) == 3
            and no(forage.taste, "蹲", "talk")
            and no(forage.taste, "crouch", "nope")
        )
        print("PASS a quiet source says so and is asked again, a good answer is remembered")
        P = forage.keep(
            dict(
                word="crouch",
                hole="蹲",
                why="low",
                met=dict(who="X", text="y", url="javascript:alert(1)"),
            )
        )
        assert P[0]["met"] is None and P[0]["used"] == []
        (t / "applications/A/mine.json").write_text(
            json.dumps({"why": {"text": "It was dark. I crouched. We crouch here.", "at": "1"}})
        )
        P = forage.keep(dict(word="Crouch", met=dict(who="X", text="y", url="https://x.example")))
        assert (
            len(P) == 1
            and P[0]["hole"] == "蹲"
            and P[0]["why"] == "low"
            and P[0]["met"]["who"] == "X"
            and P[0]["used"] == ["I crouched.", "We crouch here."]
            and forage.keep(dict(word="crouch", drop=1)) == []
        )
        print("PASS the pantry keeps why and where, and sees the word in my own sentences")
    ad = "No quad bikes, no dogs, no fences. Roll up your sleeves and join us today. Apply with your CV by Friday please. This link opens in a new tab. Imagine 500 cattle walking to grass."
    L = voice.whole_sentences(ad)
    assert L == [
        "No quad bikes, no dogs, no fences.",
        "Imagine 500 cattle walking to grass.",
    ] and all(l in ad for l in L)
    from hunger.writing import job_lines as writer

    keep = writer.ask_model
    for said, want in (
        ({"line": 2, "see": "500 cattle", "score": 9}, 1),
        ({"line": 2, "see": "500 cattle", "score": 4}, None),
        ({"line": 2, "see": "wild horses", "score": 9}, None),
        ({"line": 2}, None),
        ({"line": 0}, None),
        ({"line": 9, "see": "500 cattle", "score": 9}, None),
        ({"line": "My own nice line"}, None),
        ({}, None),
    ):
        writer.ask_model = lambda *a, said=said: said
        assert voice.choose_line("X", [(l, "u") for l in L]) == want
    writer.ask_model = keep
    print("PASS the opening line is copied from the ad; the model can only point at a number")


if __name__ == "__main__":
    main()
