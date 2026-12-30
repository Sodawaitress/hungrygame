"""Who the employer is, in one sentence of their own ad. Rules only: the sentence is taken whole or not at all, never written here."""

import re

QUOTE = "['’]"
VERBS = r"(is|are|was|has|have been|provides?|offers?|operates?|delivers?|runs?|grows?|produces?|makes?|builds?|supports?|speciali[sz]es?|works?|manages?|designs?|creates?|owns?|protects?|cares?|helps?|exists?|supplies|employs|began|started)"
NOT_ABOUT_THEM = re.compile(
    rf"\b(polic(y|ies)|drug|high standard|look(ing)? (for|to)|seek(ing|s)?|hiring|recruit|opportunit|vacanc|position|this role|the role|roles?\b|appl(y|ication|icants?)|candidates?|you|your|you{QUOTE}(ll|re|ve)|join|equal|employer of choice|accredited employer|salary|per hour|\$|contact|email|cookies?|privacy|closing|closes|visa|shifts?|hours|workplace|staff|teams?|our (people|biggest)|on the hunt|committed to (the )?(safety|creating|providing a safe)|place to work|tradies|available from|start date|required|must)\b|https?:|@|\?$",
    re.I,
)
WE_ARE = re.compile(
    rf"^(we are|we{QUOTE}re) (an?|the|one of|New Zealand{QUOTE}s|Aotearoa{QUOTE}s|proud(ly)?)\b|^we (grow|make|build|design|run|operate|provide|deliver|produce|speciali[sz]e|protect|care for|own|manage)\b|^our (mission|purpose|vision|kaupapa) is\b",
    re.I,
)


def main_words(name):
    return re.sub(
        r"\s*\(.*?\)|\b(limited|ltd|nz|new zealand|inc|group|holdings|management|the)\b\.?",
        " ",
        name,
        flags=re.I,
    ).split()


def employer_sentence(body, name, own=True):
    """the first plain sentence that says what this employer is or does; '' when the ad has none. On a page that is not the employer's own, 'we' may be the job board, so only a sentence with the name counts"""
    words = main_words(name)
    best = ""
    if not body:
        return ""
    named_first = (
        re.compile(
            r"^(?:(?:here )?at |the |about (?:us|the company)\W+)?"
            + r"\W+".join(map(re.escape, words[:2]))
            + rf"\b.{{0,60}}?\b{VERBS}\b",
            re.I,
        )
        if words and len(words[0]) > 2 or len(words) > 1
        else None
    )
    for line in re.sub(r"[ \t\u200b\xa0]+", " ", body).split("\n"):
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZĀĒĪŌŪ“\"])", line.strip()):
            sentence = sentence.strip(" •·-–*")
            length = len(sentence)
            if (
                not 45 <= length <= 260
                or sentence[-1] not in ".!"
                or NOT_ABOUT_THEM.search(sentence)
                or sentence.isupper()
            ):
                continue
            if named_first and named_first.search(sentence):
                return sentence
            if own and not best and WE_ARE.search(sentence):
                best = sentence
    return best
