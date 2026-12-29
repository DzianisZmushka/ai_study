"""Build content/course.json and content/index.json from CURRICULUM.md and lessons.

    python tools/build.py          rebuild
    python tools/build.py --check  fail if the committed files are stale
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS = ROOT / "content" / "lessons"
CURRICULUM = ROOT / "CURRICULUM.md"
MAX_PART_MINUTES = 25


def parse_curriculum(text: str) -> list[dict]:
    """Return tracks -> modules -> lessons in the order of the curriculum."""
    tracks: list[dict] = []
    module: dict | None = None
    title: list[str] = []
    desc_target: dict | None = None
    for line in text.split("\n# Программа курса\n", 1)[1].splitlines():
        if m := re.match(r"## (?:Трек \d+\. )?(.+)", line):
            tracks.append({"title": m[1], "modules": []})
            module = desc_target = None
        elif m := re.match(r"### ([A-Z]\d*)\. (.+)", line):
            module = {"id": m[1], "title": m[2], "lessons": []}
            tracks[-1]["modules"].append(module)
            desc_target = None
        elif m := re.match(r"\*\*(P\d)\. (.+?)\.\*\* (.*)", line):
            module = {"id": m[1], "title": m[2], "project": True, "description": m[3], "lessons": []}
            tracks[-1]["modules"].append(module)
            desc_target = module
        elif module and (m := re.match(r"\d+\. (.+)", line)):
            title, desc_target = [m[1]], None
        elif m := re.match(r"\s*`([A-Z]\d*\.\d+)` ⏱ (\d+) мин(?: \+ ~(\d+) мин фоном)? · после: (.+)", line):
            deps = [] if m[4] == "—" else m[4].split(", ")
            module["lessons"].append({
                "id": m[1], "title": " ".join(title).rstrip("."), "minutes": int(m[2]),
                "background": int(m[3] or 0), "deps": deps,
            })
            title = []
        elif title and line.strip():
            title.append(line.strip())
        elif desc_target and line.strip():
            desc_target["description"] += " " + line.strip()
    return [t for t in tracks if t["modules"]]


def blocks(md: str, name: str) -> list[str]:
    return re.findall(rf"^:::{name}[^\n]*\n(.*?)^:::$", md, re.M | re.S)


def parse_cards(md: str) -> list[dict]:
    cards = []
    for body in blocks(md, "cards"):
        for m in re.finditer(r"^Q: (.+?)\nA: (.+?)(?=\n+Q: |\s*\Z)", body, re.M | re.S):
            cards.append({"q": m[1].strip(), "a": m[2].strip()})
    return cards


def validate(tracks: list[dict]) -> None:
    order = {}
    for lesson in (x for t in tracks for m in t["modules"] for x in m["lessons"]):
        order[lesson["id"]] = lesson
    state: dict[str, int] = {}

    def visit(code: str) -> None:
        if state.get(code) == 1:
            sys.exit(f"dependency cycle at {code}")
        if state.get(code) == 2:
            return
        state[code] = 1
        for dep in order[code]["deps"]:
            if dep not in order:
                sys.exit(f"{code}: unknown dependency {dep}")
            visit(dep)
        state[code] = 2

    for track in tracks:
        for module in track["modules"]:
            for i, lesson in enumerate(module["lessons"], 1):
                if lesson["id"] != f"{module['id']}.{i}":
                    sys.exit(f"numbering is broken at {lesson['id']}")
                visit(lesson["id"])


def totals(tracks: list[dict]) -> str:
    def hours(minutes: int) -> str:
        return f"{minutes / 60:.0f} ч" if minutes else "—"

    rows, total = [], [0, 0, 0, 0]
    for t in tracks:
        lessons = [x for m in t["modules"] if not m.get("project") for x in m["lessons"]]
        steps = [x for m in t["modules"] if m.get("project") for x in m["lessons"]]
        values = [len(lessons), sum(x["minutes"] for x in lessons), len(steps), sum(x["minutes"] for x in steps)]
        total = [a + b for a, b in zip(total, values)]
        rows.append((t["title"], values))
    rows.append(("**Всего**", total))
    out = ["| Трек | Уроков | Время уроков | Шагов проектов | Время проектов |", "|---|---|---|---|---|"]
    out += [f"| {n} | {v[0]} | {hours(v[1])} | {v[2] or '—'} | {hours(v[3])} |" for n, v in rows]
    return "\n".join(out)


def build() -> dict[Path, str]:
    text = CURRICULUM.read_text(encoding="utf-8")
    tracks = parse_curriculum(text)
    validate(tracks)
    index = {}
    for lesson in (x for t in tracks for m in t["modules"] for x in m["lessons"]):
        path = LESSONS / f"{lesson['id']}.md"
        lesson["ready"] = path.exists()
        if path.exists():
            md = path.read_text(encoding="utf-8")
            lesson["parts"] = max(1, len(re.findall(r"^:::part ", md, re.M)))
            index[lesson["id"]] = {
                "title": lesson["title"],
                "cheat": "\n\n".join(b.strip() for b in blocks(md, "cheat")),
                "cards": parse_cards(md),
            }
    head, rest = text.split("<!-- totals:start -->\n")
    tail = rest.split("<!-- totals:end -->")[1]
    dump = lambda data: json.dumps(data, ensure_ascii=False, indent=1) + "\n"  # noqa: E731
    return {
        CURRICULUM: f"{head}<!-- totals:start -->\n{totals(tracks)}\n<!-- totals:end -->{tail}",
        ROOT / "content" / "course.json": dump({"tracks": tracks}),
        ROOT / "content" / "index.json": dump(index),
    }


if __name__ == "__main__":
    stale = []
    for path, content in build().items():
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            stale.append(path.name)
            if "--check" not in sys.argv:
                path.write_text(content, encoding="utf-8", newline="\n")
    if "--check" in sys.argv and stale:
        sys.exit(f"stale: {', '.join(stale)}. Run: python tools/build.py")
    print("updated:" if stale else "up to date", *stale)
