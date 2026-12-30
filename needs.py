"""What an ad asks for, in the ad's own words: must have, nice to have, licences. Rules only, so it runs every day for free and can never invent a line.
Ads mostly keep this under a heading ("What you'll bring"): those lines are taken as they stand. An ad without such a heading is read sentence by sentence, and only plain demands count.
needs(body) -> dict(needs, licence); a line with no "quote" is the ad's own line whole. Both may be empty when the ad really says nothing; None when it says something this file cannot read safely."""

import hashlib, re

RULES = 3  # raise it to have every kept ad read again
Q = "['’`]"
MUST = re.compile(
    rf"""^\W*(what (you{Q}?ll|you will|you) (need|bring|have)|what you bring|you{Q}?ll (bring|need|have)|you (will )?(bring|need|have)\b.{{0,30}}:?$|(what|who) (we{Q}?re|we are|are we) (looking|after|seeking)|here are some of the things we({Q}re| are)? looking|what helps you|who thrives|(that{Q}s the role, )?so who are you|who are you\b|pre.?requisites?|you will be:?$|you are:?$|you{Q}re:?$|(skills?|experience|qualifications?|requirements?|key (skills|requirements|attributes|competenc)|required|essential|minimum|core requirements|must.haves?|must have experience|knowledge)\b.{{0,60}}$|(additional|other|job|role|position|candidate|basic|physical|work|desired skills and|preferred skills and|personal|person) (requirements?|qualifications?|specifications?|attributes)|our ideal (candidate|person)|the ideal (candidate|person)|ideal (candidate|person|applicant)|about you\b(?! role)|who you are|is this you|sounds? like you|to be successful|to succeed|you{Q}?(ll| will) be (great|successful|a great fit|a good fit)|you might be|you{Q}?re (a great fit|someone|likely)|this (role )?is for (you|someone)|what your background|what makes you|who (will|would) (thrive|suit|love)|we(\s|{Q}(re|d) |\s?are |\s?would )?.{{0,14}}(looking for|love to hear from you if|need someone)\b.{{0,40}}:?$|additional discipline.specific|applicants? (must|should|need)|successful (candidate|applicant)s?\b.{{0,40}}:?$|the skills you|skills and experience)""",
    re.I,
)
NICE = re.compile(
    rf"^\W*((these|the following)\b.{{0,40}}nice to have|nice.to.haves?|nice if|it{Q}?s a bonus|bonus( points)?\b|(strongly )?(preferred|desirable|desired|advantageous)\b|(it would be|it{Q}s|would be) (great|nice|a plus|a bonus)|great if|extra (points|credit)|a plus|pluses|even better|not essential|beneficial|you may also|also (great|good|nice))",
    re.I,
)
STOP = re.compile(
    rf"^\W*(what you{Q}?(ll| will)? (actually )?(get|do|be|own|work|actually|receive|gain|love|earn)|what you{Q}re responsible|you{Q}ll (get|own|be (doing|working|responsible|joining))|what (your|a|the|an?) (typical )?(day|role|week|success)|what success|what (we|the job|we{Q}re|we{Q}ll|{Q}?s) (offer|provide|is on|on offer|offering|give|do\b)|what{Q}?s (in it|on offer|the role)|how (you{Q}|you |to |we )|the (impact|role|team|job|opportunity|company|position|perks|package|details)|(key |main |core |primary |your )?(responsibilit|duties|tasks|accountabilit|deliverabl)|day.to.day|in this role|role (overview|purpose)|why (you|join|work|us|this|choose)|benefits?\b|perks|our (benefits|offer|values|culture|commitment|process|team)|we (offer|provide)|compensation|salary|pay\b|remuneration|location|hours|about (us|the|our|\w+$)|(more )?about (?!you)|apply|application|to apply|ready to|interested|if (this|you)|interview|next steps|equal|diversity|additional information|please note|how to|job (details|type)|start(s|ing)? |training|accommodation|important information|for candidates|when you{Q}|living|join|come (and )?|recruitment|send|contact|email|disclaimer|work arrangement|reporting to|company description|the good stuff)",
    re.I,
)
SOFT = re.compile(
    r"\b(prefer(red|ably|ence)?|advantage(ous)?|bonus|desir(able|ed)|nice to have|not (essential|required|necessary)|ideally|(is|are|be|would be|a|big|definite) plus\b|benefi(cial|t)|(helpful|useful|handy|welcome|favourable|highly regarded|well regarded|great)( but| though|,|\.|$)|even better|optional)\b",
    re.I,
)
ASK = re.compile(
    rf"""\b(must (be|have|hold|speak|bring|own|possess|commit|provide|enjoy|love|pass|love|work)|(experience|references?|fitness|transport|english|vehicle|car|qualification|availability|knowledge|flexibility|licen[cs]e\w*|skills?|attitude|boots|gear|certificat\w+)\b[^.!?]{{0,50}}\b(is|are|be|would be)? ?(an? )?(required|essential|preferred|necessary|needed|a must|important|advantage|bonus|plus|desirable|beneficial|helpful|useful)|(looking for|seeking|after|need|want|require|searching for)\b[^.!?]{{0,60}}\b(reliable|motivated|enthusias\w+|experienced|hard.?working|hardworking|friendly|energetic|passionate|skilled|positive|dedicated|fit|qualified|honest|committed|keen|efficient|organi[sz]ed|proactive|people who|someone who|person who|someone with|people with)|(need|required?|have|able|expected|happy|willing|comfortable) to (be (able|physically|available|fit|reliable)|have|hold|commit|work|lift|start|drive|stand|speak|follow|pass)|(ability|able|willing(ness)?) to\b|(good|strong|excellent|great|high|sound|basic|conversational|fluent)( level of| standard of)?( \w+)?( and \w+)? (english|fitness|communication|attitude|work ethic|attention|people skills|customer service skills|time management|organisational|team player)|(minimum|at least|previous|prior|proven|\d\+?) ?[^.!?]{{0,25}}(experience|years)|physically (fit|able)|attention to detail|own (transport|vehicle|car|tools)|reliable (transport|vehicle|car)|no (previous |prior )?experience)\b""",
    re.I,
)
LIC = re.compile(
    r"\b((full|clean|valid|current|restricted|class \d|NZ|heavy|driver'?s?|drivers|driving|forklift|motorcycle|F|WTR|HT|D|manager'?s|duty manager'?s|LCQ|HSNO|security|practising|trade|electrical|EPA|C|international)['’]?s?[^.,;]{0,25}\blicen[cs]es?\b|licen[cs]e \(?class|LCQ\b|manager'?s'? certificate|duty manager'?s? certif\w+|practising certificate|first aid (certificate|certification|qualification|trained|cert)|(current|valid) (first aid|coa|certificate of approval)|\bCOA\b|endorsement\b|site ?safe\b|growsafe|wheels,? tracks|\bWTR\b|\bEWRB\b|teach\w* registration|registered (nurse|electrician|teacher|plumber|gasfitter|engineer)|annual practising)",
    re.I,
)
RIGHTS = re.compile(
    rf"work(ing)? (rights|visa|permit|holiday)|right to (live and )?work|visa\b|citizen|permanent residen|eligible to work|entitled to work|sponsorship|ITAR|export control",
    re.I,
)
AWAY = re.compile(
    rf"isn{Q}t a must|you won{Q}t be able|we{Q}re all about|^after \w+ing|this isn{Q}t|we (offer|provide|will (provide|give|train)|value|believe|are an? |celebrate|encourage)|\b(equal opportunit|reasonable accommodation|apply (now|today|via|by|online|directly)|click|please (apply|send|email|contact|call|note|include|get)|send (us )?your|cover letter|get in touch|email (us|your)|contact |our (customers|team is|company|mission|culture|people|benefits)|you{Q}ll (get|receive|earn|enjoy|love|learn|work|join|be (working|part|joining|responsible|doing))|per hour|an hour|\$\d|holiday pay|kiwisaver|discount|https?:|www\.|@|background check(s)? (will|may)|employment is|this position|this role (is|will|offers)|responsible for|opportunit(y|ies) (to|for)|referral|free (parking|gym|meals)|training (is |will be )?(provided|given)|(will be|is|are) provided|supplied|accommodation (is )?(available|provided)|not limited to|other duties|shortlisted|only (successful|applicants))",
    re.I,
)
VOICE = re.compile(
    rf"^\W*(we\b(?!{Q}?re (looking|after|seeking)| (are|also)? ?(looking|need|seek|want|require))|we{Q}(ve|ll|d)\b|our\b|at [A-Z]\w+|join\b|thank|here at|this is\b|the (lights|successful team)|come\b|play (a|your)|since|founded|in return|competitive|bespoke|xero\b|rocket lab\b|halter\b|zuru\b|benefits|sound like|be part|this isn{Q}t|always into|even if|the (position|role|job) (sits|is|reports)|tagged|you don{Q}t need|\w+ is (committed|an equal)|apply|\d+ (weeks|days)|uniform|employee|whilst|external training|work environment|discount|ongoing|career|social events|don{Q}t miss|does this|ready|interested|for more|if you)",
    re.I,
)
KIND = [
    (
        "paper",
        r"licen[cs]|degree|certificat|diploma|visa|citizen|clearance|qualifi(ed|cation)|tertiary|bachelor|master'?s|\bPhD\b|\bCA\b|\bCPA\b|apprenticeship|\bNZQA\b",
    ),
    (
        "years",
        r"^\W*(\d+|\w+)\+?( ?(-|to|–) ?\d+)?\+? (years?|months?)\W*(of )?(relevant |professional |industry |work )*(experience)?\W*$|^\W*senior(ity)?\W*$",
    ),
    (
        "lead",
        r"\b(lead(ing|ership)?|manag(e|ing) (a |people|teams?|staff|others|multiple)|mentor|coach(ing)?|supervis|people manag|project manag|stakeholder manag)",
    ),
    (
        "run",
        r"\b(aws|azure|gcp|cloud|kubernetes|docker|linux|network(s|ing)?\b(?! event)|devops|infrastructure|sre|terraform|ci/cd|site reliability|active directory|sysadmin|observability)\b",
    ),
    (
        "code",
        r"\b(python|java(script)?|typescript|react|c\+\+|c#|\.net|golang|rust|ruby|rails|kotlin|swift|sql|git|coding|programming|software (engineer|develop)|develop(ing|er) software|full.?stack|front.?end|back.?end|api|apis|embedded|firmware|matlab|scripting|code)\b",
    ),
    (
        "data",
        r"\b(data|analy(tics|sis|tical|se)|excel\b|spreadsheets?|report(s|ing)|numbers|numer|metrics|statist|financial|accounting|budget|forecast|modelling|payroll|reconcil|power ?bi|tableau|tax)",
    ),
    (
        "fix",
        r"\b(problem.?solv|troubleshoot|root.cause|diagnos|debug|solv(e|ing)|investigat|fault|solutions?.(focused|oriented))",
    ),
    (
        "make",
        r"\b(design|cad|prototype|manufactur|assembl|composite|machin(ing|ist)|weld|solder|nx\b|solidworks|build(ing)? (a |hardware|physical)|figma|drawings?|mechanical|avionics|propulsion|structur(es|al)|aerospace|spacecraft|test(ing)? (equipment|hardware))",
    ),
    (
        "hands",
        r"\b(physical|fit(ness)?\b|lift(ing)?|outdoor|farm|orchard|kitchen|cook|chef|food|barista|coffee|animals?|plants?|garden|tractor|machinery|(hand|power|hydraulic) tools|on your feet|stand(ing)? for|kg|heights?|manual|harvest|pick(ing|er)|housekeep|clean(ing)?|drive\b|driving|warehouse|hand.?eye|horticult|weather)",
    ),
    (
        "people",
        r"\b(communicat|customers?|guests?|team|people|interpersonal|relationship|stakeholders?|english|verbal|written|writing|present(ing|ation)|collaborat|friendly|hospitality|service\b|sales|passion|manners|respect|negotiat|partners?|clients?|listen|empath|attitude|personality|smile|social)",
    ),
    (
        "care",
        r"\b(detail|organi[sz](ed|ation|e|ational)\b|reliab|punctual|safety|procedures?|rules|instructions|accura|quality|time management|priorit|deadlines?|hygiene|complian|careful|trustworth|honest|professional|presentation|polic|standards?|on time|commit)",
    ),
    (
        "own",
        r"\b(initiative|self.?(motivat|start|manag|direct|driven)|independen|autonom|proactive|ambigu|own(ership)\b|unsupervised|curious|curiosity|adaptab|flexib|fast.?paced|learn|motivat|pressure|driven|bias (to|for|towards) action|resilien|entrepreneur|change|multi.?task|calm|energ|hard.?working|work ethic|ownership|willing)",
    ),
]
KIND = [(k, re.compile(p, re.I)) for k, p in KIND]
group = lambda s: next((k for k, p in KIND if p.search(s)), "other")
BUL = re.compile(r"^[\s•·▪●○◦‣*\-–—✅✔✓➤►→🏞️🌱⭐☀✨👉]+|^\(?\d{1,2}[.)]\s+")


def pieces(body):
    """lines; one long run of text is cut at bullets, known headings and sentence ends"""
    out = []
    for l in re.sub(r"[ \t\u200b]+", " ", body).split("\n"):
        l = l.strip()
        if len(l) > 200:
            out += [
                p
                for p in re.split(
                    r"\s+[•·▪●✅✔✓➤►]\s*|\s+-\s+(?=[A-Z])|(?<=[.!?:])\s+(?=[A-Z\"“])|\s+(?=(?:What You|What you|About You|About you|Who We|Requirements:|Skills|Key Responsibilities|What We Offer|What we offer|How to [Aa]pply|Responsibilities|Benefits|Ideal [Cc]andidate)\b)",
                    l,
                )
                if p
            ]
        elif l:
            out.append(l)
    return [p.strip() for p in out if p.strip()]


def heading(l):
    """is this line a title for what follows?  -> 'must', 'nice', 'stop' or ''"""
    s = BUL.sub("", l).strip(" *_#")
    n = len(s.split())
    if s.isupper() or n <= 3:
        s = s.rstrip(".! ")
    if not s or n > 14 or (s[-1] in ".!;," and not s.isupper()):
        return ""
    shaped = s[-1] in ":?" or s.isupper() or not BUL.match(l)
    if not shaped:
        return ""
    if NICE.search(s) and (s[-1] == ":" or n <= 9):
        return "nice"
    if STOP.search(s):
        return "stop" if n <= 9 or s[-1] in ":?" else ""
    if (
        s[-1] not in ":?"
        and not s.isupper()
        and re.match(
            r"(experienced?|knowledge|skill(s|ed)?|qualifi(ed|cations?)|minimum|required|essential) (and \w+ )?(of|in|with|as|across|at|on|within|to|a|an|\w+ing)\b",
            s,
            re.I,
        )
    ):
        return ""  # "Experience with maps" is a demand, not a title
    if (
        MUST.search(s)
        and (s[-1] in ":?" or s.isupper() or n <= 6)
        and not re.search(r"\b\d|\byears?\b", s)
    ):
        return "must"
    return "stop" if s.isupper() and n >= 2 else "label" if s[-1] == ":" and n <= 9 else ""


def short(s):
    """the line itself, or its first clause when it is long; never a changed word"""
    s = re.sub(r"\s+", " ", BUL.sub("", s)).strip(" .;:,-–*")
    if len(s) > 118:
        for p in (
            r"(?<=[.!?])\s",
            r"\s[–—(]|;\s|:\s",
            r",\s(?=(including|such as|with|and|ideally|particularly|preferably|especially|as well|so)\b)",
            r",\s",
        ):
            m = next((m for m in re.finditer(p, s) if 24 < m.start() < 118), None)
            if m:
                s = s[: m.start()]
                break
        else:
            s = s[:112].rsplit(" ", 1)[0] + " …"
    s = s.strip(" .;:,-–")
    return s[:1].upper() + s[1:]


def needs(body, strict=False):
    L = pieces(body)
    state = ""
    got = []
    titled = False
    for i, l in enumerate(L):
        h = heading(l)
        if h == "label":
            continue
        if h:
            state = "" if h == "stop" else h
            titled |= h == "must"
            continue
        if state and VOICE.search(l):
            state = ""
            continue
        if state:
            got.append((l, state))
    if not titled or not any(g[1] == "must" for g in got):
        got = (
            [(l, "ask") for l in L]
            if not got
            else [(l, "ask") for l in L if (l, "nice") not in got]
            + [g for g in got if g[1] == "nice"]
        )
    if strict and not titled:
        return None
    need, lic, seen = [], [], set()

    def add(to, s, must, ask=False):
        q = re.sub(r"\s+", " ", BUL.sub("", s)).strip()
        m = len(q) > 118 and (LIC.search(q) if to is lic else ask and ASK.search(q))
        w = short(q[m.start() :] if m else q)
        k = re.sub(r"\W+", " ", w.lower()).strip()
        if (
            len(w) < 4
            or re.fullmatch(
                r"(must|nice to|you) haves?|(core |key )?(competenc\w+|skills|requirements|attributes|experience|qualifications)( required)?",
                k,
            )
            or k in seen
            or any(k in o or o in k for o in seen if min(len(k), len(o)) > 18)
        ):
            return
        seen.add(k)
        q = q if len(q) <= 300 else q[:296].rsplit(" ", 1)[0] + " …"
        to.append(
            dict(
                what=w,
                **({"quote": q} if q.strip(" .;:,-–") != w else {}),
                must=must,
                **({} if to is lic else {"group": group(w)}),
            )
        )

    for l, how in got:
        parts = [p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z])", l) if p]
        for s in parts if how == "ask" or len(l) > 160 else [l]:
            if (
                RIGHTS.search(s)
                or AWAY.search(s)
                or (how == "ask" and re.match(r"\W*(you will be|the position)", s, re.I))
                or len(s.split()) > 60
                or s.endswith("?")
            ):
                continue
            if re.search(
                r"\bno (previous |prior |relevant )?experience\b[^.]{0,20}(needed|required|necessary)?|experience (is )?not (required|needed|necessary|essential)",
                s,
                re.I,
            ):
                continue  # that is good news, shown as a mark, not a demand
            if how == "ask" and not ASK.search(s) and not LIC.search(s):
                continue
            if how != "ask" and len(s.split()) < 2 and not re.search(r"[A-Z#+]", s):
                continue
            add(
                lic if LIC.search(s) else need,
                s,
                how != "nice"
                and (
                    not SOFT.search(s)
                    or bool(re.search(r"\b(minimum|at least|must|need to have)\b", s, re.I))
                ),
                how == "ask",
            )
    for s in (
        p for l in L for p in re.split(r"(?<=[.!?])\s+(?=[A-Z])", l)
    ):  # a licence counts wherever the ad names it
        if LIC.search(s) and not AWAY.search(s) and not RIGHTS.search(s) and len(s.split()) < 40:
            add(lic, s, not SOFT.search(s), True)
    if (
        not need
        and not lic
        and (
            titled
            or re.search(
                r"\b(experience|skills?|must|essential|require[sd]?|looking for|ability)\b",
                body,
                re.I,
            )
        )
        and not re.search(r"no (previous |prior )?experience", body, re.I)
    ):
        return None
    return dict(needs=need[:30], licence=lic[:6])


def named(job, r):
    """the same line in the same job keeps the same id, so a person's answers stay attached. Lines kept from an earlier day pass today's filter too"""
    return {
        k: [
            dict(
                id="n-"
                + hashlib.sha1(f"{job}\n{n.get('quote') or n['what']}".encode()).hexdigest()[:10],
                **n,
            )
            for n in r[k]
            if not AWAY.search(n.get("quote") or n["what"]) and n["what"][-1] != "?"
        ]
        for k in ("needs", "licence")
    }
