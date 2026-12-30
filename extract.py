"""Facts a machine can read safely from an ad. Conservative on purpose: a miss is fine, a false claim is not."""

import html, re

NZ = re.compile(
    r"New Zealand|\bNZ\b|Auckland|Wellington|Christchurch|Tauranga|Hamilton|Dunedin|Hawkes Bay|Warkworth|Mahia"
)
TAGS = {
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
KINDS = [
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


def text(s):
    s = re.sub(r"</(p|li|h\d|div|ul)>|<br\s*/?>", "\n", html.unescape(html.unescape(s or "")))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"<[^>]+>", "", s).replace("\xa0", " ")).strip()


def facts(title, body):
    lines = body.split("\n")
    f = []
    says = lambda p, no=r"\b(not|unable|cannot|no)\b": any(
        re.search(p, l, re.I) and not re.search(no, l, re.I) for l in lines
    )
    if says(
        r"(open to|consider|provide)[^.]{0,40}visa sponsorship|visa (sponsorship|assistance)[^.]{0,30}(provided|available|offered)"
    ):
        f.append("visa")
    if says(
        r"\bno (relevant |prior |previous )?experience (is )?(required|needed|necessary)",
        no=r"(?!x)x",
    ):
        f.append("noexp")
    if re.search(r"U\.?S\.? citizenship (is )?required", body, re.I):
        f.append("us")
    elif re.search(r"ineligible for this role if you do not hold citizenship", body, re.I):
        f.append("nationality")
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
        tags=[k for k, p in TAGS.items() if re.search(p, body)],
        flags=f,
        level=level,
        kind=next((k for k, p in KINDS if re.search(p, title, re.I)), "Other"),
    )


SAYS = re.compile(
    r"work(ing)? rights|right to (live and )?work|(eligible|entitled|authori[sz]ed|allowed|able) to (legally )?(live and )?work in (NZ|New Zealand|Aotearoa)|\bwork(ing)?( holiday)? (visas?|permit)|working holiday (maker|worker|visa)s?|\bvisa\b[^.]{0,40}\bwork\b|\b(NZ|New Zealand|Aus\w*)[^.]{0,25}(citizen|residen(t|cy)\b|passport)|\b(citizen|permanent resident)|\bsponsor(ship)?\b",
    re.I,
)
IDLE = re.compile(
    r"visa status|student visa|visas (and|,|contracts)|sponsorships|brand|executive sponsor|Green Card|lawful|admitted into|while you're here|no reason you can't|enjoy(ing)? your working|counts towards|give details",
    re.I,
)
HEAD = r"(?:Job Summary|Job Description|Keyskills Not Mentioned|Similar Jobs|What [Ww]e[’']re [Ll]ooking [Ff]or|You[’']ll [Nn]eed|What you[’']ll need|Requirements|Interested\?|What You[’']ll Get|What[’']s on Offer|What we offer|What We Offer|Key details|If this sounds like you|Sound like your)\b:?"


def rights(body):
    """who may apply, in the ad's own words -> (marks, short quote). Nothing found is ([], '')"""
    hits = []
    for s in re.split(
        r"(?<=[.!?])\s+|\s*[\n•✅✨☀⚡]+\s*|\s+-\s+|" + HEAD, re.sub(r"[ \t]+", " ", body)
    ):
        m = SAYS.search(s)
        if (
            not m
            or IDLE.search(s)
            or (
                re.search("sponsor", m[0], re.I)
                and not re.search(r"visa|AEW|AEWV|work|offer|available|candidate|not|no\b", s, re.I)
            )
        ):
            continue
        a, b = len(s[: m.start()].split()), len(s[: m.end()].split())
        w = s.split()
        lo, hi = max(0, a - 12), min(len(w), b + 12)
        if len(w) <= 26:
            lo, hi = 0, len(w)
        q = " ".join(w[lo:hi]).strip(" -–:,*")
        f = []
        spon = re.search(r"sponsor", q, re.I)
        no = spon and re.search(
            r"\b(no|not|unable|cannot|can't|don't|without)\b[^.]{0,45}sponsor|sponsor\w*[^.]{0,25}\bnot\b",
            q,
            re.I,
        )
        if no:
            f.append("nosponsor")
        elif spon:
            f.append("visa")
        whv = re.search(r"working holiday", q, re.I)
        open_ = re.search(
            r"(work(ing)?|valid|relevant|current|open|holiday) (work |working |NZ |New Zealand |relevant |and )*(visa|permit)|right to (live and )?work|work(ing)? rights|(eligible|entitled) to work",
            q,
            re.I,
        )
        own = re.search(r"citizen|residen(t|cy)|passport|New Zealander", q, re.I)
        if (
            re.search(r"working holiday visa", q, re.I)
            and re.search(r"\b(must|essential|require[sd]?|valid|current)\b", q, re.I)
            and not own
            and not re.search(
                r"right|including|welcome|other|\bopen\b|perfect for|consider|encouraged|\bor [^.]{0,30}(visa|permit)",
                q,
                re.I,
            )
        ):
            f.append("whv")
        elif (
            own
            and not open_
            and not spon
            and not re.search(r"\bU\.?S\b|NATO|Japan|off-shore", s)
            and not re.search(r"visa|permit", q, re.I)
            and re.search(r"\b(must|only|required?|need|open to|ineligible)\b", q, re.I)
        ):
            f.append("residents")
        elif (
            open_
            and not spon
            and not re.search(r"depending on|consider (some|any)|perfect for|\bOK\b", q, re.I)
        ):
            f.append("rights")
        hits.append((f, ("… " if lo else "") + q + (" …" if hi < len(w) else "")))
    if not hits:
        return [], ""
    hits.sort(key=lambda h: -len(h[0]))
    marks = list(dict.fromkeys(x for f, _ in hits for x in f))
    if "nosponsor" in marks:
        marks = [x for x in marks if x != "visa"]
    no = next((q for f, q in hits if "nosponsor" in f), "")
    return marks, hits[0][1] + (" " + no if no and no != hits[0][1] else "")
