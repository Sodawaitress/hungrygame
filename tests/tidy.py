"""The page's scripts and styles stay small and findable: no long functions, no name used twice, no file left out."""

import json
import pathlib
import re
import sys

WEB = pathlib.Path(__file__).parent.parent / "web"
LONGEST_FUNCTION = 120
LONGEST_FILE = 600


def functions(text):
    """[(name, lines)] of everything that starts at the left edge; prettier puts its end there too"""
    found, name, start = [], None, 0
    for number, line in enumerate(text.split("\n")):
        begins = re.match(r"(?:const|let|function|async function) (\w+)", line)
        if begins:
            name, start = begins[1], number
            found.append((name, 1))
        elif name and re.match(r"[})\]]", line):
            found[-1] = (name, number - start + 1)
            name = None
    return found


def main():
    problems, seen = [], {}
    parts = json.loads((WEB / "parts.json").read_text())
    listed = {f"{kind}/{name}" for kind, names in parts.items() for name in names}
    for file in sorted([*WEB.rglob("*.js"), *WEB.rglob("*.css")]):
        name = str(file.relative_to(WEB))
        text = file.read_text()
        if name.rsplit(".", 1)[0] not in listed:
            problems.append(f"{name} is not in parts.json, so it is not in the page")
        if file.suffix == ".js" and text.count("\n") > LONGEST_FILE:
            problems.append(f"{name} has more than {LONGEST_FILE} lines")
        for function, lines in functions(text) if file.suffix == ".js" else []:
            if function in seen:
                problems.append(f"{function} is in {name} and in {seen[function]}")
            seen[function] = name
            if lines > LONGEST_FUNCTION:
                problems.append(f"{function} in {name} is {lines} lines long")
    print("\n".join("PROBLEM " + problem for problem in problems) or "tidy")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
