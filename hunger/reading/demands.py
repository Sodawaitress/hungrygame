"""What an ad asks for, in the ad's own words: must have, nice to have, licences. Rules only, so it runs every day for free and can never invent a line.
Ads mostly keep this under a heading ("What you'll bring"): those lines are taken as they stand. An ad without such a heading is read sentence by sentence, and only plain demands count.
needs(body) -> dict(needs, licence); a line with no "quote" is the ad's own line whole. Both may be empty when the ad really says nothing; None when it says something this file cannot read safely."""

import hashlib, re

RULES_VERSION = 3  # raise it to have every kept ad read again
QUOTE = "['’`]"
MUST = re.compile(
    rf"""^\W*(what (you{QUOTE}?ll|you will|you) (need|bring|have)|what you bring|you{QUOTE}?ll (bring|need|have)|you (will )?(bring|need|have)\b.{{0,30}}:?$|(what|who) (we{QUOTE}?re|we are|are we) (looking|after|seeking)|here are some of the things we({QUOTE}re| are)? looking|what helps you|who thrives|(that{QUOTE}s the role, )?so who are you|who are you\b|pre.?requisites?|you will be:?$|you are:?$|you{QUOTE}re:?$|(skills?|experience|qualifications?|requirements?|key (skills|requirements|attributes|competenc)|required|essential|minimum|core requirements|must.haves?|must have experience|knowledge)\b.{{0,60}}$|(additional|other|job|role|position|candidate|basic|physical|work|desired skills and|preferred skills and|personal|person) (requirements?|qualifications?|specifications?|attributes)|our ideal (candidate|person)|the ideal (candidate|person)|ideal (candidate|person|applicant)|about you\b(?! role)|who you are|is this you|sounds? like you|to be successful|to succeed|you{QUOTE}?(ll| will) be (great|successful|a great fit|a good fit)|you might be|you{QUOTE}?re (a great fit|someone|likely)|this (role )?is for (you|someone)|what your background|what makes you|who (will|would) (thrive|suit|love)|we(\s|{QUOTE}(re|d) |\s?are |\s?would )?.{{0,14}}(looking for|love to hear from you if|need someone)\b.{{0,40}}:?$|additional discipline.specific|applicants? (must|should|need)|successful (candidate|applicant)s?\b.{{0,40}}:?$|the skills you|skills and experience)""",
    re.I,
)
NICE = re.compile(
    rf"^\W*((these|the following)\b.{{0,40}}nice to have|nice.to.haves?|nice if|it{QUOTE}?s a bonus|bonus( points)?\b|(strongly )?(preferred|desirable|desired|advantageous)\b|(it would be|it{QUOTE}s|would be) (great|nice|a plus|a bonus)|great if|extra (points|credit)|a plus|pluses|even better|not essential|beneficial|you may also|also (great|good|nice))",
    re.I,
)
STOP = re.compile(
    rf"^\W*(what you{QUOTE}?(ll| will)? (actually )?(get|do|be|own|work|actually|receive|gain|love|earn)|what you{QUOTE}re responsible|you{QUOTE}ll (get|own|be (doing|working|responsible|joining))|what (your|a|the|an?) (typical )?(day|role|week|success)|what success|what (we|the job|we{QUOTE}re|we{QUOTE}ll|{QUOTE}?s) (offer|provide|is on|on offer|offering|give|do\b)|what{QUOTE}?s (in it|on offer|the role)|how (you{QUOTE}|you |to |we )|the (impact|role|team|job|opportunity|company|position|perks|package|details)|(key |main |core |primary |your )?(responsibilit|duties|tasks|accountabilit|deliverabl)|day.to.day|in this role|role (overview|purpose)|why (you|join|work|us|this|choose)|benefits?\b|perks|our (benefits|offer|values|culture|commitment|process|team)|we (offer|provide)|compensation|salary|pay\b|remuneration|location|hours|about (us|the|our|\w+$)|(more )?about (?!you)|apply|application|to apply|ready to|interested|if (this|you)|interview|next steps|equal|diversity|additional information|please note|how to|job (details|type)|start(s|ing)? |training|accommodation|important information|for candidates|when you{QUOTE}|living|join|come (and )?|recruitment|send|contact|email|disclaimer|work arrangement|reporting to|company description|the good stuff)",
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
LICENCE = re.compile(
    r"\b((full|clean|valid|current|restricted|class \d|NZ|heavy|driver'?s?|drivers|driving|forklift|motorcycle|F|WTR|HT|D|manager'?s|duty manager'?s|LCQ|HSNO|security|practising|trade|electrical|EPA|C|international)['’]?s?[^.,;]{0,25}\blicen[cs]es?\b|licen[cs]e \(?class|LCQ\b|manager'?s'? certificate|duty manager'?s? certif\w+|practising certificate|first aid (certificate|certification|qualification|trained|cert)|(current|valid) (first aid|coa|certificate of approval)|\bCOA\b|endorsement\b|site ?safe\b|growsafe|wheels,? tracks|\bWTR\b|\bEWRB\b|teach\w* registration|registered (nurse|electrician|teacher|plumber|gasfitter|engineer)|annual practising)",
    re.I,
)
RIGHTS = re.compile(
    rf"work(ing)? (rights|visa|permit|holiday)|right to (live and )?work|visa\b|citizen|permanent residen|eligible to work|entitled to work|sponsorship|ITAR|export control",
    re.I,
)
AWAY = re.compile(
    rf"isn{QUOTE}t a must|you won{QUOTE}t be able|we{QUOTE}re all about|^after \w+ing|this isn{QUOTE}t|we (offer|provide|will (provide|give|train)|value|believe|are an? |celebrate|encourage)|\b(equal opportunit|reasonable accommodation|apply (now|today|via|by|online|directly)|click|please (apply|send|email|contact|call|note|include|get)|send (us )?your|cover letter|get in touch|email (us|your)|contact |our (customers|team is|company|mission|culture|people|benefits)|you{QUOTE}ll (get|receive|earn|enjoy|love|learn|work|join|be (working|part|joining|responsible|doing))|per hour|an hour|\$\d|holiday pay|kiwisaver|discount|https?:|www\.|@|background check(s)? (will|may)|employment is|this position|this role (is|will|offers)|responsible for|opportunit(y|ies) (to|for)|referral|free (parking|gym|meals)|training (is |will be )?(provided|given)|(will be|is|are) provided|supplied|accommodation (is )?(available|provided)|not limited to|other duties|shortlisted|only (successful|applicants))",
    re.I,
)
VOICE = re.compile(
    rf"^\W*(we\b(?!{QUOTE}?re (looking|after|seeking)| (are|also)? ?(looking|need|seek|want|require))|we{QUOTE}(ve|ll|d)\b|our\b|at [A-Z]\w+|join\b|thank|here at|this is\b|the (lights|successful team)|come\b|play (a|your)|since|founded|in return|competitive|bespoke|xero\b|rocket lab\b|halter\b|zuru\b|benefits|sound like|be part|this isn{QUOTE}t|always into|even if|the (position|role|job) (sits|is|reports)|tagged|you don{QUOTE}t need|\w+ is (committed|an equal)|apply|\d+ (weeks|days)|uniform|employee|whilst|external training|work environment|discount|ongoing|career|social events|don{QUOTE}t miss|does this|ready|interested|for more|if you)",
    re.I,
)
TOPICS = [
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
TOPICS = [(topic, re.compile(pattern, re.I)) for topic, pattern in TOPICS]
topic_of = lambda line: next((topic for topic, pattern in TOPICS if pattern.search(line)), "other")
BULLET = re.compile(r"^[\s•·▪●○◦‣*\-–—✅✔✓➤►→🏞️🌱⭐☀✨👉]+|^\(?\d{1,2}[.)]\s+")


def split_lines(body):
    """lines; one long run of text is cut at bullets, known headings and sentence ends"""
    found = []
    for line in re.sub(r"[ \t\u200b]+", " ", body).split("\n"):
        line = line.strip()
        if len(line) > 200:
            found += [
                piece
                for piece in re.split(
                    r"\s+[•·▪●✅✔✓➤►]\s*|\s+-\s+(?=[A-Z])|(?<=[.!?:])\s+(?=[A-Z\"“])|\s+(?=(?:What You|What you|About You|About you|Who We|Requirements:|Skills|Key Responsibilities|What We Offer|What we offer|How to [Aa]pply|Responsibilities|Benefits|Ideal [Cc]andidate)\b)",
                    line,
                )
                if piece
            ]
        elif line:
            found.append(line)
    return [piece.strip() for piece in found if piece.strip()]


def heading_kind(line):
    """is this line a title for what follows?  -> 'must', 'nice', 'stop' or ''"""
    title = BULLET.sub("", line).strip(" *_#")
    length = len(title.split())
    if title.isupper() or length <= 3:
        title = title.rstrip(".! ")
    if not title or length > 14 or (title[-1] in ".!;," and not title.isupper()):
        return ""
    shaped = title[-1] in ":?" or title.isupper() or not BULLET.match(line)
    if not shaped:
        return ""
    if NICE.search(title) and (title[-1] == ":" or length <= 9):
        return "nice"
    if STOP.search(title):
        return "stop" if length <= 9 or title[-1] in ":?" else ""
    if (
        title[-1] not in ":?"
        and not title.isupper()
        and re.match(
            r"(experienced?|knowledge|skill(s|ed)?|qualifi(ed|cations?)|minimum|required|essential) (and \w+ )?(of|in|with|as|across|at|on|within|to|a|an|\w+ing)\b",
            title,
            re.I,
        )
    ):
        return ""  # "Experience with maps" is a demand, not a title
    if (
        MUST.search(title)
        and (title[-1] in ":?" or title.isupper() or length <= 6)
        and not re.search(r"\b\d|\byears?\b", title)
    ):
        return "must"
    return (
        "stop"
        if title.isupper() and length >= 2
        else "label"
        if title[-1] == ":" and length <= 9
        else ""
    )


def shorten(line):
    """the line itself, or its first clause when it is long; never a changed word"""
    line = re.sub(r"\s+", " ", BULLET.sub("", line)).strip(" .;:,-–*")
    if len(line) > 118:
        for cut in (
            r"(?<=[.!?])\s",
            r"\s[–—(]|;\s|:\s",
            r",\s(?=(including|such as|with|and|ideally|particularly|preferably|especially|as well|so)\b)",
            r",\s",
        ):
            found = next(
                (found for found in re.finditer(cut, line) if 24 < found.start() < 118), None
            )
            if found:
                line = line[: found.start()]
                break
        else:
            line = line[:112].rsplit(" ", 1)[0] + " …"
    line = line.strip(" .;:,-–")
    return line[:1].upper() + line[1:]


def read_demands(body, strict=False):
    lines = split_lines(body)
    state = ""
    found = []
    has_heading = False
    for index, line in enumerate(lines):
        kind = heading_kind(line)
        if kind == "label":
            continue
        if kind:
            state = "" if kind == "stop" else kind
            has_heading |= kind == "must"
            continue
        if state and VOICE.search(line):
            state = ""
            continue
        if state:
            found.append((line, state))
    if not has_heading or not any(item[1] == "must" for item in found):
        found = (
            [(line, "ask") for line in lines]
            if not found
            else [(line, "ask") for line in lines if (line, "nice") not in found]
            + [item for item in found if item[1] == "nice"]
        )
    if strict and not has_heading:
        return None
    demands, licences, seen = [], [], set()

    def keep_line(target, sentence, must, ask=False):
        quote = re.sub(r"\s+", " ", BULLET.sub("", sentence)).strip()
        starts_at = len(quote) > 118 and (
            LICENCE.search(quote) if target is licences else ask and ASK.search(quote)
        )
        words = shorten(quote[starts_at.start() :] if starts_at else quote)
        key = re.sub(r"\W+", " ", words.lower()).strip()
        if (
            len(words) < 4
            or re.fullmatch(
                r"(must|nice to|you) haves?|(core |key )?(competenc\w+|skills|requirements|attributes|experience|qualifications)( required)?",
                key,
            )
            or key in seen
            or any(key in other or other in key for other in seen if min(len(key), len(other)) > 18)
        ):
            return
        seen.add(key)
        quote = quote if len(quote) <= 300 else quote[:296].rsplit(" ", 1)[0] + " …"
        target.append(
            dict(
                what=words,
                **({"quote": quote} if quote.strip(" .;:,-–") != words else {}),
                must=must,
                **({} if target is licences else {"group": topic_of(words)}),
            )
        )

    for line, how in found:
        parts = [part for part in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line) if part]
        for sentence in parts if how == "ask" or len(line) > 160 else [line]:
            if (
                RIGHTS.search(sentence)
                or AWAY.search(sentence)
                or (how == "ask" and re.match(r"\W*(you will be|the position)", sentence, re.I))
                or len(sentence.split()) > 60
                or sentence.endswith("?")
            ):
                continue
            if re.search(
                r"\bno (previous |prior |relevant )?experience\b[^.]{0,20}(needed|required|necessary)?|experience (is )?not (required|needed|necessary|essential)",
                sentence,
                re.I,
            ):
                continue  # that is good news, shown as a mark, not a demand
            if how == "ask" and not ASK.search(sentence) and not LICENCE.search(sentence):
                continue
            if how != "ask" and len(sentence.split()) < 2 and not re.search(r"[A-Z#+]", sentence):
                continue
            keep_line(
                licences if LICENCE.search(sentence) else demands,
                sentence,
                how != "nice"
                and (
                    not SOFT.search(sentence)
                    or bool(re.search(r"\b(minimum|at least|must|need to have)\b", sentence, re.I))
                ),
                how == "ask",
            )
    for sentence in (
        part for line in lines for part in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line)
    ):  # a licence counts wherever the ad names it
        if (
            LICENCE.search(sentence)
            and not AWAY.search(sentence)
            and not RIGHTS.search(sentence)
            and len(sentence.split()) < 40
        ):
            keep_line(licences, sentence, not SOFT.search(sentence), True)
    if (
        not demands
        and not licences
        and (
            has_heading
            or re.search(
                r"\b(experience|skills?|must|essential|require[sd]?|looking for|ability)\b",
                body,
                re.I,
            )
        )
        and not re.search(r"no (previous |prior )?experience", body, re.I)
    ):
        return None
    return dict(needs=demands[:30], licence=licences[:6])


def with_ids(job_id, demands):
    """the same line in the same job keeps the same id, so a person's answers stay attached. Lines kept from an earlier day pass today's filter too"""
    return {
        kind: [
            dict(
                id="n-"
                + hashlib.sha1(
                    f"{job_id}\n{demand.get('quote') or demand['what']}".encode()
                ).hexdigest()[:10],
                **demand,
            )
            for demand in demands[kind]
            if not AWAY.search(demand.get("quote") or demand["what"]) and demand["what"][-1] != "?"
        ]
        for kind in ("needs", "licence")
    }
