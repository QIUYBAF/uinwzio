"""Offline ProjectOS document checks. Python 3.9+, standard library only.

Run from a checkout: python -B 00_ProjectOS/tools/check_project_os.py
Exit 0 = structural checks passed, 1 = review findings, 2 = unreadable input.
No network, writes, asset inspection, link following, scheduling or git operations.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OS = ROOT / "00_ProjectOS"
KEY = re.compile(r"[A-Z][A-Z0-9]*-[A-Z0-9]+")
STATE = r"ACTIVE|WAITING|DONE|ARCHIVE"
PRIVATE = re.compile(
    r"(?:drive|docs)\.google\.com/(?:drive/|file/|open\?|document/|spreadsheets/|presentation/)"
    r"|chatgpt\.com/(?:library|space|c/)|(?:libfile_|page_)[a-f0-9]{24,}"
    r"|\b(?:file[ _-]?)?id[ :：=`]+1[\w-]{24,64}\b", re.I
)
FIELDS = ("RESULT", "CHANGED", "TEST", "OPEN", "NEXT", "SYNC_BACK")


def main():
    paths = [ROOT / "AGENTS.md", ROOT / "README.md"]
    for folder in (OS, OS / "projects", OS / "workflows"):
        paths.extend(sorted(folder.glob("*.md")))
    docs = {}
    errors = []
    for path in paths:
        if path.is_symlink() or ROOT not in path.resolve().parents:
            raise ValueError(f"unexpected path: {path.name}")
        docs[path] = path.read_text(encoding="utf-8-sig")
        for n, line in enumerate(docs[path].splitlines(), 1):
            if PRIVATE.search(line):
                # Keep locators out of logs, including failure reports.
                errors.append(f"{path.relative_to(ROOT)}:{n} review private locator")

    def table(filename):
        rows = {}
        for line in docs[OS / filename].splitlines():
            cols = [v.strip() for v in line.strip().strip("|").split("|")]
            if not cols or not KEY.fullmatch(cols[0]):
                continue
            key = cols[0]
            if key in rows:
                errors.append(f"{filename}: duplicate {key}")
            rows[key] = cols
        if not rows:
            errors.append(f"{filename}: no project rows")
        return rows

    routes = table("CODEX_ROUTER.md")
    board = table("ACTIVE_INDEX.md")
    homes = set()
    for key in sorted(routes.keys() | board.keys()):
        route, row = routes.get(key, []), board.get(key, [])
        if len(route) < 2 or len(row) < 4:
            errors.append(f"{key}: missing route or status row")
            continue
        target = route[1].strip("`")
        home = ROOT / target
        if (home.parent != OS / "projects" or home not in docs
                or not home.name.startswith(key + "_")):
            errors.append(f"{key}: invalid or missing PROJECT_HOME")
            continue
        homes.add(home)
        relative = home.relative_to(OS).as_posix()
        if f"]({relative})" not in row[3]:
            errors.append(f"{key}: board and router disagree on HOME")
        body = docs[home]
        status = re.findall(rf"^\*\*STATUS:\*\*[ \t]*({STATE})\b", body, re.M)
        if len(status) != 1 or not re.match(rf"{status[0]}\b", row[2]):
            errors.append(f"{key}: missing, duplicated or inconsistent STATUS")
        actions = re.findall(r"^\*\*NEXT:\*\*(.*)$", body, re.M)
        if len(actions) != 1 or not actions[0].strip(" \t\\"):
            errors.append(f"{key}: expected one nonempty NEXT")

    # A research appendix may share the project prefix without being a HOME.
    for path, body in docs.items():
        if path.parent == OS / "projects" and path not in homes:
            if re.search(r"^\*\*(?:STATUS|NEXT):\*\*", body, re.M):
                errors.append(f"{path.name}: unlisted project card")
    template = docs[OS / "CODEX_SYNC_BACK_TEMPLATE.md"]
    fields = re.findall(r"^(?:## )?([A-Z_]+)(?=[ \t]|$)", template, re.M)
    if tuple(fields) != FIELDS:
        errors.append("CODEX_SYNC_BACK_TEMPLATE.md: expected " + " / ".join(FIELDS))

    print(f"{len(docs)} documents, {len(homes)} project homes, {len(errors)} findings")
    for item in errors:
        print(item)
    return int(bool(errors))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, UnicodeError, ValueError, KeyError) as exc:
        print(f"Cannot check ProjectOS: {exc}", file=sys.stderr)
        sys.exit(2)
