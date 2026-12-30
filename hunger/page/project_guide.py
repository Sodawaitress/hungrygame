"""Hand-written project guides. A guide shows on jobs whose ad mentions `tag`. The code shown is cut from the tested project, never typed here."""

import re

from hunger.paths import ROOT

STOCK_PROJECT = ROOT / "projects/stock"


def cut_from_code(path, name):
    code = re.search(
        rf"[ \t]*// <{name}>\n(.*?)[ \t]*// </{name}>", (STOCK_PROJECT / path).read_text(), re.S
    )[1].rstrip("\n")
    pad = min(len(line) - len(line.lstrip()) for line in code.splitlines() if line.strip())
    return "\n".join(line[pad:] for line in code.splitlines())


STOCK = dict(
    id="stock",
    tag="net",
    title="Build a small stock system in C#",
    pic="stock.png",
    alt="The working version: a stock list with three products, how many are on hand, and one marked Reorder",
    lead="A shop sells online and keeps goods in two warehouses. Your program knows how many are left and never sells one that is not there.",
    code="https://github.com/Sodawaitress/hungrygame/tree/main/projects/stock",
    asks=dict(
        title="What the Cin7 junior ad asks for, and where this shows it",
        rows=[
            ["C#, .NET, ASP.NET MVC", "The whole program: controllers, models and Razor views"],
            [
                "SQL and relational databases such as SQL Server",
                "Five tables, a unique index, a transaction",
            ],
            ["REST APIs and HTTP", "An endpoint the online shop sends orders to"],
            [
                "HTML, CSS, JavaScript, DOM, API responses",
                "A product page that updates its count by itself",
            ],
            ["Unit testing and Git", "Tests for the hard cases, one commit for each step"],
        ],
    ),
    tables=[
        ["Product", "SKU, name, when to reorder"],
        ["Location", "Auckland, Christchurch"],
        ["StockLevel", "How many of a product are in a location now"],
        ["StockMovement", "Why the number changed. Rows are added, never edited"],
        ["SalesOrder", "Which shop, which order number. The pair is unique"],
    ],
    rules=[
        "Stock never goes below zero, even when many people buy at the same moment.",
        "The same order sent twice counts once. Shops resend when the network drops.",
        "Every change leaves a row in the history, and the history adds up to the count.",
    ],
    steps=[
        [
            "Show the products",
            "Make an ASP.NET Core MVC project. Add the Product table with Entity Framework Core, a list page and an add page.",
            "You can add a product, and a second one with the same SKU is refused with a clear message.",
        ],
        [
            "Add locations and history",
            "Add Location, StockLevel and StockMovement. Receiving goods changes the level and adds a movement in one transaction.",
            "You receive 10, the count says 10, and the history says why.",
        ],
        [
            "Move and sell without going below zero",
            "Put every change through one service class. Check and update in a single SQL statement.",
            "Twenty buyers try at once for 5 mugs. Exactly 5 succeed.",
        ],
        [
            "Take orders from a shop",
            "Add POST /api/orders. Take every line of the order, or none. Answer 201 for new, 200 for already received, 409 for not enough stock.",
            "Send the same order twice and the stock drops once.",
        ],
        [
            "Make the page live",
            "Use JavaScript to fetch the count from your API and change it on the product page.",
            "Leave the page open, send an order, and the number changes without a reload.",
        ],
        [
            "Run it on SQL Server",
            "Change the connection string and run the same tests again. The ad names SQL Server, and it locks rows differently from SQLite.",
            "The same tests pass on both databases.",
        ],
        [
            "Write the README",
            "Say what it does, the three rules, how to run it, and what you left out. Say where you used AI and how you checked it.",
            "Someone who has never seen it can run it from the README alone.",
        ],
    ],
    explain=[
        "Why check and update in one statement? What goes wrong if you read the count first?",
        "Why keep a history as well as a count? What would you do if they disagreed?",
        "What happens when two copies of one order arrive at the same moment?",
        "Which part did AI write, and how did you find out whether it was right?",
    ],
    note="The ad also mentions .NET Framework, the older Windows-only version. Controllers, views and models work in much the same way there. Start-up and configuration are different. This project uses the current .NET, which also runs on a Mac.",
)
PROJECTS = [{**STOCK, "sample": cut_from_code("Stock.Web/StockService.cs", "rule")}]
