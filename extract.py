"""Facts a machine can read safely from an ad. Conservative on purpose: a miss is fine, a false claim is not."""
import html, re
NZ = re.compile(r"New Zealand|\bNZ\b|Auckland|Wellington|Christchurch|Tauranga|Hamilton|Dunedin|Hawkes Bay|Warkworth|Mahia")
TAGS = {"python": r"\bPython\b", "js": r"\b(JavaScript|TypeScript)\b", "sql": r"\bSQL\b", "net": r"C#|\.NET\b", "web": r"\bHTML\b",
        "git": r"\bGit\b|\bGitHub\b", "api": r"\bREST(ful)?\b(?= API|\b)", "linux": r"\bLinux\b", "cloud": r"\b(AWS|Azure|GCP)\b",
        "aicode": r"\b(Cursor|Copilot|Claude Code)\b", "hands": r"\bsoldering\b|\b(hand|power) tools\b",
        "cs": r"(degree|qualification) in [^.\n]{0,40}(Computer Science|Software Engineering)", "excel": r"\bExcel\b"}
KINDS = [("Software", r"software|full.?stack|back.?end|front.?end|android|firmware|developer|site reliability|c\+\+|forward deployed|xeroforce|identity & auth|agentic"),
         ("Data and AI", r"\bdata\b|machine learning|\bai\b"), ("IT", r"^(senior )?it |business system"),
         ("Production", r"technician|operator|laminator|apprentice|assembly|production|quality control"),
         ("Customer support", r"customer|support|onboarding|training"), ("Finance", r"financ|account(ant|ing|s)|payroll|\btax\b|billing|fp&a"), ("People", r"talent|people|recruit|employer brand|compensation|early careers"),
         ("Supply chain", r"supply|supplier|buyer|inventory|planner"),
         ("Marketing and design", r"marketing|brand|social|content|media|design(er)?\b|copy|events|activation|graphic"),
         ("Sales and commercial", r"sales|commercial|business development"), ("Engineering", r"engineer|analyst|avionics|propulsion"),
         ("Product and management", r"product|project|manager|director|head|lead")]

def text(s):
    s = re.sub(r"</(p|li|h\d|div|ul)>|<br\s*/?>", "\n", html.unescape(html.unescape(s or "")))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"<[^>]+>", "", s).replace("\xa0", " ")).strip()

def facts(title, body):
    lines = body.split("\n"); f = []
    says = lambda p, no=r"\b(not|unable|cannot|no)\b": any(re.search(p, l, re.I) and not re.search(no, l, re.I) for l in lines)
    if says(r"(open to|consider|provide)[^.]{0,40}visa sponsorship|visa (sponsorship|assistance)[^.]{0,30}(provided|available|offered)"): f.append("visa")
    if says(r"\bno (relevant |prior |previous )?experience (is )?(required|needed|necessary)", no=r"(?!x)x"): f.append("noexp")
    if re.search(r"U\.?S\.? citizenship (is )?required", body, re.I): f.append("us")
    elif re.search(r"ineligible for this role if you do not hold citizenship", body, re.I): f.append("nationality")
    level = "senior" if re.search(r"\b(senior|lead|principal|head|director|manager|vp|supervisor|experienced|II|III)\b", title, re.I) else \
            "entry" if re.search(r"\b(junior|associate|graduate|apprentice|intern|coordinator|administrator|clerk|receptionist)\b", title, re.I) else ""
    return dict(tags=[k for k, p in TAGS.items() if re.search(p, body)], flags=f, level=level,
                kind=next((k for k, p in KINDS if re.search(p, title, re.I)), "Other"))
