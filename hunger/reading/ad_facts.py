"""Facts a machine can read safely from an ad. Conservative on purpose: a miss is fine, a false claim is not."""

import html, re

IN_NEW_ZEALAND = re.compile(
    r"New Zealand|\bNZ\b|Auckland|Wellington|Christchurch|Tauranga|Hamilton|Dunedin|Hawkes Bay|Warkworth|Mahia"
)
SKILLS = {
    "python": r"\bPython\b",
    "js": r"\b(JavaScript|TypeScript)\b",
    "sql": r"\bSQL\b",
    "net": r"C#|\.NET\b",
    "web": r"\bHTML\b",
    "git": r"\bGit\b|\bGitHub\b",
    "api": r"\bREST(ful)?\b(?= API|\b)",
    "linux": r"\bLinux\b",
    "cloud": r"\b(AWS|Azure|GCP)\b",
    "aicode": r"\b(Cursor|Copilot|Claude Code)\b",
    "hands": r"\bsoldering\b|\b(hand|power) tools\b",
    "cs": r"(degree|qualification) in [^.\n]{0,40}(Computer Science|Software Engineering)",
    "excel": r"\bExcel\b",
}
LINES_OF_WORK = [
    (
        "Software",
        r"software|full.?stack|back.?end|front.?end|android|firmware|developer|site reliability|c\+\+|forward deployed|xeroforce|identity & auth|agentic",
    ),
    ("Data and AI", r"\bdata\b|machine learning|\bai\b"),
    ("IT", r"^(senior )?it |business system"),
    ("Production", r"technician|operator|laminator|apprentice|assembly|production|quality control"),
    ("Customer support", r"customer|support|onboarding|training"),
    ("Finance", r"financ|account(ant|ing|s)|payroll|\btax\b|billing|fp&a"),
    ("People", r"talent|people|recruit|employer brand|compensation|early careers"),
    ("Supply chain", r"supply|supplier|buyer|inventory|planner"),
    (
        "Marketing and design",
        r"marketing|brand|social|content|media|design(er)?\b|copy|events|activation|graphic",
    ),
    ("Sales and commercial", r"sales|commercial|business development"),
    ("Engineering", r"engineer|analyst|avionics|propulsion"),
    ("Product and management", r"product|project|manager|director|head|lead"),
]


def plain_text(ad_html):
    ad_html = re.sub(
        r"</(p|li|h\d|div|ul)>|<br\s*/?>", "\n", html.unescape(html.unescape(ad_html or ""))
    )
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"<[^>]+>", "", ad_html).replace("\xa0", " ")).strip()


def read_facts(title, body):
    lines = body.split("\n")
    flags = []
    any_line_says = lambda pattern, unless=r"\b(not|unable|cannot|no)\b": any(
        re.search(pattern, line, re.I) and not re.search(unless, line, re.I) for line in lines
    )
    if any_line_says(
        r"(open to|consider|provide)[^.]{0,40}visa sponsorship|visa (sponsorship|assistance)[^.]{0,30}(provided|available|offered)"
    ):
        flags.append("visa")
    if any_line_says(
        r"\bno (relevant |prior |previous )?experience (is )?(required|needed|necessary)",
        unless=r"(?!x)x",
    ):
        flags.append("noexp")
    if re.search(r"U\.?S\.? citizenship (is )?required", body, re.I):
        flags.append("us")
    elif re.search(r"ineligible for this role if you do not hold citizenship", body, re.I):
        flags.append("nationality")
    level = (
        "senior"
        if re.search(
            r"\b(senior|lead|principal|head|director|manager|vp|supervisor|experienced|II|III)\b",
            title,
            re.I,
        )
        else "entry"
        if re.search(
            r"\b(junior|associate|graduate|apprentice|intern|coordinator|administrator|clerk|receptionist)\b",
            title,
            re.I,
        )
        else ""
    )
    return dict(
        tags=[name for name, pattern in SKILLS.items() if re.search(pattern, body)],
        flags=flags,
        level=level,
        kind=next(
            (name for name, pattern in LINES_OF_WORK if re.search(pattern, title, re.I)), "Other"
        ),
    )


ABOUT_RIGHTS = re.compile(
    r"work(ing)? rights|right to (live and )?work|(eligible|entitled|authori[sz]ed|allowed|able) to (legally )?(live and )?work in (NZ|New Zealand|Aotearoa)|\bwork(ing)?( holiday)? (visas?|permit)|working holiday (maker|worker|visa)s?|\bvisa\b[^.]{0,40}\bwork\b|\b(NZ|New Zealand|Aus\w*)[^.]{0,25}(citizen|residen(t|cy)\b|passport)|\b(citizen|permanent resident)|\bsponsor(ship)?\b",
    re.I,
)
NOT_ABOUT_RIGHTS = re.compile(
    r"visa status|student visa|visas (and|,|contracts)|sponsorships|brand|executive sponsor|Green Card|lawful|admitted into|while you're here|no reason you can't|enjoy(ing)? your working|counts towards|give details",
    re.I,
)
HEADINGS = r"(?:Job Summary|Job Description|Keyskills Not Mentioned|Similar Jobs|What [Ww]e[’']re [Ll]ooking [Ff]or|You[’']ll [Nn]eed|What you[’']ll need|Requirements|Interested\?|What You[’']ll Get|What[’']s on Offer|What we offer|What We Offer|Key details|If this sounds like you|Sound like your)\b:?"


def who_can_apply(body):
    """who may apply, in the ad's own words -> (marks, short quote). Nothing found is ([], '')"""
    hits = []
    for sentence in re.split(
        r"(?<=[.!?])\s+|\s*[\n•✅✨☀⚡]+\s*|\s+-\s+|" + HEADINGS, re.sub(r"[ \t]+", " ", body)
    ):
        found = ABOUT_RIGHTS.search(sentence)
        if (
            not found
            or NOT_ABOUT_RIGHTS.search(sentence)
            or (
                re.search("sponsor", found[0], re.I)
                and not re.search(
                    r"visa|AEW|AEWV|work|offer|available|candidate|not|no\b", sentence, re.I
                )
            )
        ):
            continue
        start, end = len(sentence[: found.start()].split()), len(sentence[: found.end()].split())
        words = sentence.split()
        first, last = max(0, start - 12), min(len(words), end + 12)
        if len(words) <= 26:
            first, last = 0, len(words)
        quote = " ".join(words[first:last]).strip(" -–:,*")
        new_marks = []
        sponsor = re.search(r"sponsor", quote, re.I)
        refusal = sponsor and re.search(
            r"\b(no|not|unable|cannot|can't|don't|without)\b[^.]{0,45}sponsor|sponsor\w*[^.]{0,25}\bnot\b",
            quote,
            re.I,
        )
        if refusal:
            new_marks.append("nosponsor")
        elif sponsor:
            new_marks.append("visa")
        working_holiday = re.search(r"working holiday", quote, re.I)
        any_visa = re.search(
            r"(work(ing)?|valid|relevant|current|open|holiday) (work |working |NZ |New Zealand |relevant |and )*(visa|permit)|right to (live and )?work|work(ing)? rights|(eligible|entitled) to work",
            quote,
            re.I,
        )
        residents_word = re.search(r"citizen|residen(t|cy)|passport|New Zealander", quote, re.I)
        if (
            re.search(r"working holiday visa", quote, re.I)
            and re.search(r"\b(must|essential|require[sd]?|valid|current)\b", quote, re.I)
            and not residents_word
            and not re.search(
                r"right|including|welcome|other|\bopen\b|perfect for|consider|encouraged|\bor [^.]{0,30}(visa|permit)",
                quote,
                re.I,
            )
        ):
            new_marks.append("whv")
        elif (
            residents_word
            and not any_visa
            and not sponsor
            and not re.search(r"\bU\.?S\b|NATO|Japan|off-shore", sentence)
            and not re.search(r"visa|permit", quote, re.I)
            and re.search(r"\b(must|only|required?|need|open to|ineligible)\b", quote, re.I)
        ):
            new_marks.append("residents")
        elif (
            any_visa
            and not sponsor
            and not re.search(r"depending on|consider (some|any)|perfect for|\bOK\b", quote, re.I)
        ):
            new_marks.append("rights")
        hits.append(
            (new_marks, ("… " if first else "") + quote + (" …" if last < len(words) else ""))
        )
    if not hits:
        return [], ""
    hits.sort(key=lambda hit: -len(hit[0]))
    marks = list(dict.fromkeys(mark for new_marks, _ in hits for mark in new_marks))
    if "nosponsor" in marks:
        marks = [mark for mark in marks if mark != "visa"]
    refusal = next((quote for new_marks, quote in hits if "nosponsor" in new_marks), "")
    return marks, hits[0][1] + (" " + refusal if refusal and refusal != hits[0][1] else "")
