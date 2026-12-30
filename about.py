"""Who the employer is, in one sentence of their own ad. Rules only: the sentence is taken whole or not at all, never written here."""

import re

Q = "['’]"
DOES = r"(is|are|was|has|have been|provides?|offers?|operates?|delivers?|runs?|grows?|produces?|makes?|builds?|supports?|speciali[sz]es?|works?|manages?|designs?|creates?|owns?|protects?|cares?|helps?|exists?|supplies|employs|began|started)"
NOT = re.compile(
    rf"\b(polic(y|ies)|drug|high standard|look(ing)? (for|to)|seek(ing|s)?|hiring|recruit|opportunit|vacanc|position|this role|the role|roles?\b|appl(y|ication|icants?)|candidates?|you|your|you{Q}(ll|re|ve)|join|equal|employer of choice|accredited employer|salary|per hour|\$|contact|email|cookies?|privacy|closing|closes|visa|shifts?|hours|workplace|staff|teams?|our (people|biggest)|on the hunt|committed to (the )?(safety|creating|providing a safe)|place to work|tradies|available from|start date|required|must)\b|https?:|@|\?$",
    re.I,
)
SAYS = re.compile(
    rf"^(we are|we{Q}re) (an?|the|one of|New Zealand{Q}s|Aotearoa{Q}s|proud(ly)?)\b|^we (grow|make|build|design|run|operate|provide|deliver|produce|speciali[sz]e|protect|care for|own|manage)\b|^our (mission|purpose|vision|kaupapa) is\b",
    re.I,
)


def core(name):
    return re.sub(
        r"\s*\(.*?\)|\b(limited|ltd|nz|new zealand|inc|group|holdings|management|the)\b\.?",
        " ",
        name,
        flags=re.I,
    ).split()


def who(body, name, own=True):
    """the first plain sentence that says what this employer is or does; '' when the ad has none. On a page that is not the employer's own, 'we' may be the job board, so only a sentence with the name counts"""
    w = core(name)
    best = ""
    if not body:
        return ""
    first = (
        re.compile(
            r"^(?:(?:here )?at |the |about (?:us|the company)\W+)?"
            + r"\W+".join(map(re.escape, w[:2]))
            + rf"\b.{{0,60}}?\b{DOES}\b",
            re.I,
        )
        if w and len(w[0]) > 2 or len(w) > 1
        else None
    )
    for l in re.sub(r"[ \t\u200b\xa0]+", " ", body).split("\n"):
        for s in re.split(r"(?<=[.!?])\s+(?=[A-ZĀĒĪŌŪ“\"])", l.strip()):
            s = s.strip(" •·-–*")
            n = len(s)
            if not 45 <= n <= 260 or s[-1] not in ".!" or NOT.search(s) or s.isupper():
                continue
            if first and first.search(s):
                return s
            if own and not best and SAYS.search(s):
                best = s
    return best
