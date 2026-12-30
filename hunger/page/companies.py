"""The only hand-written part: company introductions and immigration rules. From the companies' own pages and INZ, checked 2026-12-29."""

HAVE = {
    "detail": "Attention to detail",
    "tidy": "Organised",
    "farm": "Interest in farming",
    "cs": "Computer science or software degree",
    "debug": "Troubleshooting",
    "data": "Reading data and logs",
    "explain": "Explaining technical things simply",
    "hands": "Hand tools, basic soldering",
    "lab": "Lab or workshop experience",
    "python": "Python",
    "js": "JavaScript or TypeScript",
    "sql": "SQL",
    "aibuild": "Built AI tools or workflows",
    "aicode": "AI coding tools",
    "project": "Projects to show",
    "biz": "Commercial sense",
    "push": "Getting people to work together",
    "acc": "Accounting qualification",
    "service": "Customer service experience",
    "call": "Calling customers",
    "cs3": "3+ years with customers",
    "net": "C# and .NET",
    "web": "HTML and web basics",
    "git": "Git",
    "dev3": "3+ years in development",
    "api": "REST APIs",
    "linux": "Linux",
    "fast": "Fast learner",
    "fulltime": "Ready for full-time work",
    "team": "Teamwork",
    "cloud": "Cloud platforms",
    "incident": "Incident response",
    "dist": "Large backend systems",
    "excel": "Excel",
    "own": "Taking ownership",
}
KIND = {
    "R": "making things with your hands",
    "I": "finding out why",
    "A": "creating something new",
    "S": "helping people",
    "E": "making things happen",
    "C": "putting things in order",
}
SWE = "Software Engineer is on the Green List, Tier 1. The pay must be at least $72.80 an hour, and there are qualification conditions."
UNK = "Which INZ occupation this job matches has not been checked. For the Skilled Migrant Category the pay must be at least $35.00 an hour, or $52.50 for skill level 4 and 5 or unlisted occupations."
# INZ accredited employer list, looked up by hand (the site refuses automated reading)
INZ_CHECKED = "2026-12-29"
BARE = {"pushpay": ("Pushpay", "https://pushpay.com/")}


def R(match, want, kind, route=UNK, up=(), note=""):
    """one job with a hand-written introduction, found by the start of its title"""
    return dict(match=match, want=want.split(), kind=kind, route=route, up=list(up), note=note)


COMPANIES = [
    dict(
        id="halter",
        site="https://www.halterhq.com/en-nz",
        name="Halter",
        place="Auckland",
        scene="cow",
        hook="500 cows get up and walk to fresh grass on their own",
        inz="HALTER LIMITED",
        line="No dogs, no fences, no quad bikes. Cows wear solar collars and the farmer draws a line on a phone.",
        about=[
            "More than 1 million collars, on hundreds of farms and ranches.",
            "Collars are not repaired. They have to last 6 to 10 years outdoors, so the team studies why things break.",
        ],
        people=[
            "One person wanted to go into investment banking, started here mapping farms, and moved to finance after 10 months.",
            "One mechanical engineering graduate joined in 2017, led hardware from 2020 and joined the executive team in 2023.",
            "The first software engineer joined before finishing university and was leading product engineering 5 years later.",
        ],
        src="https://www.halterhq.com/en-nz/careers",
        roles=[
            R(
                "Mapping Specialist",
                "detail tidy farm debug",
                "CS",
                up=["Customer Experience Technical Support Manager"],
            ),
            R(
                "Junior Software Engineer - Fleet Operations",
                "cs debug data explain detail farm",
                "IC",
                SWE,
                [
                    "Intermediate Software Engineer - Product & Engineering",
                    "Senior Software Engineer - Product & Engineering",
                ],
                "Includes weekend on-call shifts.",
            ),
            R(
                "Test Lab Technician",
                "lab hands detail tidy team",
                "RC",
                "Electronic Engineering Technician is on the Green List, Tier 1. Whether this job counts depends on the actual work, and the conditions have not been checked.",
                ["Senior Hardware Test Engineer - Automation & Product Quality"],
            ),
        ],
    ),
    dict(
        id="cin7",
        site="https://www.cin7.com/",
        name="Cin7",
        place="Auckland",
        scene="boxes",
        hook="Someone has to know how many are left in stock",
        inz="CIN7 LIMITED",
        line="Inventory software that connects online shops, warehouses and shipping.",
        about=[
            "Millions of sales orders a month, and more than 500 connected systems.",
            "Work from home 3 days a week, plus 30 days every half-year from anywhere in the world.",
        ],
        people=[
            "The junior engineering ad says you learn beside senior engineers, then take on bigger pieces of work."
        ],
        src="https://jobs.lever.co/cin7",
        roles=[
            R("Associate Software Engineer", "cs project net sql web git aicode", "IA", SWE),
            R(
                "Technical Support Specialist",
                "cs3 debug explain call fast",
                "SI",
                "ICT Customer Support Officer is on the amber list. That affects the Skilled Work Experience pathway, not the points pathway. Whether this job counts depends on the actual work.",
                ["Senior Support Enablement Specialist"],
            ),
        ],
    ),
    dict(
        id="zuru",
        site="https://www.zuru.com/",
        name="ZURU",
        place="Auckland",
        scene="toys",
        hook="It started with toys. Now it wants to rebuild how houses are made",
        inz="ZURU NEW ZEALAND LIMITED",
        line="One of the world's largest toy companies, also in shampoo, pet care and building technology.",
        about=[
            "Started in 2003 by two brothers. Now more than 5,000 people across 30-plus locations.",
            "The factory teams are in China, and some jobs work with both countries.",
        ],
        people=[
            "In the junior AI job you own something from week one: one week to build a working tool for a department."
        ],
        src="https://jobs.ashbyhq.com/zuru",
        roles=[
            R(
                "Junior AI Integration Engineer",
                "python js aicode aibuild explain project",
                "ASE",
                SWE + " Whether this job counts as Software Engineer depends on the actual work.",
                ["Engineering Lead"],
            ),
            R(
                "Junior Data & AI Engineer",
                "sql python data fast explain project",
                "IC",
                "Which INZ occupation this job matches has not been checked.",
                ["Data & AI Engineer"],
            ),
            R("Commercial Graduate", "biz push explain own", "ES", up=["Commercial Executive"]),
        ],
    ),
    dict(
        id="rocketlab",
        site="https://rocketlabcorp.com/",
        name="Rocket Lab",
        place="Auckland",
        scene="rocket",
        hook="Work in Auckland on things that leave the planet",
        inz="ROCKET LAB LIMITED",
        line="Builds rockets and spacecraft. Electron is one of the most frequently launched rockets in the world.",
        warn="Citizenship matters here. Because of US export rules, people without citizenship of New Zealand, Australia, Japan, Switzerland, an EU or a NATO country may not be able to do these jobs. Some dual citizens may not either.",
        about=[
            "In New Zealand they hire everyone from workshop staff and apprentices to flight software engineers."
        ],
        people=[
            "Composite apprentices are paid while they train for 3 to 4 years and finish as qualified technicians."
        ],
        src="https://job-boards.greenhouse.io/rocketlab",
        roles=[
            R(
                "Composite Apprentice",
                "fulltime fast hands team",
                "RC",
                up=["Composite Technician"],
            ),
            R("Software Engineer - Web Services", "cs dev3 api linux js sql git", "IA", SWE),
        ],
    ),
    dict(
        id="xero",
        site="https://www.xero.com/nz/",
        name="Xero",
        place="Wellington, Auckland, Hawke's Bay",
        scene="ledger",
        hook="Small business owners do their books at midnight. This is for them",
        inz="XERO LIMITED",
        line="Accounting software for small business.",
        about=[
            "Offices in several New Zealand cities.",
            "The ads say you can apply even if your experience does not match everything.",
        ],
        people=[
            "The support ad is written for two kinds of people: service workers who studied accounting, and accountants who would rather help people."
        ],
        src="https://jobs.ashbyhq.com/xero",
        roles=[
            R(
                "Love helping people",
                "acc service call explain own",
                "SC",
                up=["Financial Accountant"],
            ),
            R(
                "Engineer - Xeroforce",
                "python aibuild js git fast",
                "IA",
                SWE,
                ["Senior Engineer - Xeroforce"],
            ),
        ],
    ),
    dict(
        id="auror",
        site="https://www.auror.co/",
        name="Auror",
        place="Auckland, or remote in New Zealand",
        scene="shop",
        hook="Organised groups steal from shops. This team connects the clues",
        inz="AUROR LIMITED",
        line="Helps retailers deal with organised crime. The goal is to halve violent retail crime in 5 years.",
        about=[
            "They release 10 to 15 small changes on an average day.",
            "Customers in New Zealand, Australia, the US, Canada and the UK.",
        ],
        people=[
            "The manager for this team started as a tester, became a web developer and now leads engineers, 13 years in."
        ],
        src="https://jobs.ashbyhq.com/auror",
        roles=[
            R(
                "Senior Software Engineer (Integrations Stream)",
                "net api dist cloud own aicode explain",
                "IE",
                SWE,
            )
        ],
    ),
    dict(
        id="tracksuit",
        site="https://www.gotracksuit.com/",
        name="Tracksuit",
        place="Auckland",
        scene="chart",
        hook="How many people remember a brand? They keep count",
        inz="TRACKSUIT LIMITED",
        line="Tracks whether people know and like a brand.",
        about=[
            "5 years old, used by more than 1,000 brands in New Zealand, Australia, the US and the UK."
        ],
        people=["The ads say an engineer who likes marketing and design has an advantage."],
        src="https://jobs.ashbyhq.com/tracksuit",
        roles=[
            R(
                "Senior Site Reliability Engineer",
                "incident cloud python debug explain aicode",
                "IC",
                "Which INZ occupation this job matches has not been checked.",
            )
        ],
    ),
]
