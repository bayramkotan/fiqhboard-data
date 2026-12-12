"""Where a passage is in the sources: the volume and page of every place a phrase occurs, with the text around it.

    python tools/locate.py quduri "النية"            in one work (its id in works.json)
    python tools/locate.py all "لا صلاة لمن لم يقرأ"  in every fetched work
    python tools/locate.py kashshaf "النية" --limit 5 --width 120

Vowel marks, tatweel and the forms of alif, ya and ta marbuta are ignored, as in fiqhboard's search. The page is
the printed edition's, read from OpenITI's page markers ("PageV02P135" closes page 135 of volume 2): this is what
a position's "vol" and "page" give, and what makes it "reviewed".
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
REMOVE = {chr(c) for c in range(0x064B, 0x0660)} | {"ٰ", "ـ"}
MAP = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه"}
PAGE = re.compile(r"PageV(\d+)P(\d+)")


def fold(text: str) -> tuple[str, list[int]]:
    out, index = [], []
    for i, ch in enumerate(text):
        if ch in REMOVE:
            continue
        out.append(MAP.get(ch, ch))
        index.append(i)
    return "".join(out), index


def clean(text: str) -> str:
    text = PAGE.sub(" ", text)
    text = re.sub(r"(?m)^#+ ?|~~|ms\d+|\s+", " ", text)
    return " ".join(text.split())


def search(work: str, phrase: str, limit: int, width: int) -> int:
    entry = json.loads((SOURCES / "sources.json").read_text(encoding="utf-8"))["works"][work]
    text = (SOURCES / work / entry["version"]).read_text(encoding="utf-8-sig")
    body = text.split("#META#Header#End#", 1)[-1]
    folded, index = fold(body)
    needle, _ = fold(" ".join(phrase.split()))
    found = 0
    start = 0
    while found < limit:
        at = folded.find(needle, start)
        if at < 0:
            break
        start = at + len(needle)
        here = index[at]
        page = PAGE.search(body, here)                   # the marker that closes this page
        where = f"{int(page.group(1))}/{int(page.group(2))}" if page else "?"
        context = clean(body[max(0, here - width): here + len(phrase) + width])
        print(f"{work:<12} {where:>8}   …{context}…")
        found += 1
    return found


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    opt = lambda name, default: int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default
    limit, width = opt("--limit", 10), opt("--width", 80)
    args = [a for a in args if not a.isdigit() or a not in (str(limit), str(width))]
    works = json.loads((SOURCES / "sources.json").read_text(encoding="utf-8"))["works"]
    which = list(works) if args[0] == "all" else [args[0]]
    unknown = [w for w in which if w not in works]
    if unknown:
        print(f"no fetched text for {', '.join(unknown)}; the works: {', '.join(works)}", file=sys.stderr)
        return 2
    total = sum(search(w, " ".join(args[1:]), limit, width) for w in which)
    if not total:
        print("not found", file=sys.stderr)
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
