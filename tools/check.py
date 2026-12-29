"""Quality gate for lessons and labs. See CONTENT_GUIDE.md.

    cd labs; uv run python ../tools/check.py            all lessons, labs without a model
    cd labs; uv run python ../tools/check.py E1 --model  one module, labs with a running Ollama
"""
import importlib.util
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ["Зачем", "Объяснение", "Разбор примера", "Практика", "Типичные ошибки", "Шпаргалка", "Карточки"]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

spec = importlib.util.spec_from_file_location("pyrunner", ROOT / "assets" / "pyrunner.py")
pyrunner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pyrunner)

STACK = json.loads((ROOT / "content" / "stack.json").read_text(encoding="utf-8"))
problems: list[str] = []


def fail(lesson: str, text: str) -> None:
    problems.append(f"{lesson}: {text}")


def exercises(md: str) -> list[dict]:
    result = []
    for args, body in re.findall(r"^:::ex ([^\n]*)\n(.*?)^:::$", md, re.M | re.S):
        ex = {k: a or b for k, a, b in re.findall(r'(\w+)=(?:"([^"]*)"|(\S+))', args)}
        key, sections = "text", {"text": []}
        for line in body.splitlines():
            if m := re.fullmatch(r"--- (\w+)", line):
                key = m[1]
                sections[key] = []
            else:
                sections[key].append(line)
        result.append(ex | {k: "\n".join(v).strip("\n") for k, v in sections.items()})
    return result


def check_python(lesson: str, ex: dict) -> None:
    solved = json.loads(pyrunner.run(ex["solution"], ex["tests"]))
    if solved["error"] or not solved["results"] or not all(r["ok"] for r in solved["results"]):
        fail(lesson, f"{ex['id']}: эталон не проходит тесты: {solved}")
    started = json.loads(pyrunner.run(ex["starter"], ex["tests"]))
    if not started["error"] and all(r["ok"] for r in started["results"]):
        fail(lesson, f"{ex['id']}: стартовый код проходит тесты")


def check_lesson(lesson: dict) -> None:
    code = lesson["id"]
    md = (ROOT / "content" / "lessons" / f"{code}.md").read_text(encoding="utf-8")
    for path in re.findall(r"\{\{([\w.]+)\}\}", md):
        value = STACK
        for key in path.split("."):
            value = value.get(key) if isinstance(value, dict) else None
        if not isinstance(value, str):
            fail(code, f"в stack.json нет строки {path}")
    headings = re.findall(r"^## (.+)$", md, re.M)
    if headings != SECTIONS:
        fail(code, f"разделы: {headings}")
    if len(re.findall(r"^:::\w+", md, re.M)) - len(re.findall(r"^:::(?:part|widget) ", md, re.M)) != len(re.findall(r"^:::$", md, re.M)):
        fail(code, "не все блоки закрыты")
    if not build.blocks(md, "own"):
        fail(code, "нет блока own")
    if lesson["minutes"] > build.MAX_PART_MINUTES and lesson["parts"] < 2:
        fail(code, "урок длиннее 25 минут не разбит на части")
    if not 3 <= len(build.parse_cards(md)) <= 5:
        fail(code, f"карточек {len(build.parse_cards(md))}, нужно 3–5")
    items = exercises(md)
    if len(items) < 2 or len({e["id"] for e in items}) != len(items):
        fail(code, "нужно от двух упражнений с разными id")
    for ex in items:
        name = f"{ex['id']}"
        if ex["type"] == "py":
            check_python(code, ex)
        elif ex["type"] == "choice":
            options = re.split(r"\n(?=- \[)", ex["options"])
            if not all(re.fullmatch(r"- \[( |x)\] .+? :: .+", o, re.S) for o in options):
                fail(code, f"{name}: у варианта нет пояснения")
            if not any(o.startswith("- [x]") for o in options):
                fail(code, f"{name}: нет верного варианта")
        elif ex["type"] == "num":
            float(ex["value"])
            if "why" not in ex:
                fail(code, f"{name}: нет разбора")
        elif ex["type"] == "open":
            if not {"criteria", "solution"} <= ex.keys():
                fail(code, f"{name}: нужны criteria и solution")
        elif ex["type"] == "lab":
            folder = ROOT / "labs" / code.replace(".", "/")
            for file in ("task.py", "solution.py", "test_task.py"):
                if not (folder / file).exists():
                    fail(code, f"нет {folder.relative_to(ROOT) / file}")
        else:
            fail(code, f"{name}: неизвестный тип {ex['type']}")


def pytest(folder: Path, *args: str) -> subprocess.CompletedProcess:
    marker = [] if "--model" in sys.argv else ["-m", "not model"]
    return subprocess.run([sys.executable, "-m", "pytest", "-q", str(folder), *marker, *args],
                          cwd=ROOT / "labs", capture_output=True, text=True, encoding="utf-8")


def check_lab(test: Path) -> None:
    folder = test.parent
    code = f"{folder.parent.name}.{folder.name}"
    result = pytest(folder, "--solution")
    if result.returncode or "--model" in sys.argv and "skipped" in result.stdout:
        fail(code, f"эталон не проходит тесты:\n{result.stdout[-1500:]}")
    if pytest(folder).returncode != 1:
        fail(code, "стартовый код должен падать на тестах")


only = [a for a in sys.argv[1:] if not a.startswith("--")]
wanted = lambda code: not only or code.split(".")[0] in only  # noqa: E731
tracks = json.loads(build.build()[ROOT / "content" / "course.json"])["tracks"]
ready = [x for t in tracks for m in t["modules"] for x in m["lessons"] if x["ready"] and wanted(x["id"])]
for item in ready:
    check_lesson(item)
labs = [p for p in sorted((ROOT / "labs").glob("*/*/test_task.py")) if wanted(p.parent.parent.name)]
with ThreadPoolExecutor(1 if "--model" in sys.argv else 4) as pool:
    list(pool.map(check_lab, labs))
print("\n".join(problems) or f"Готово: уроков {len(ready)}, labs {len(labs)}, ошибок нет")
sys.exit(bool(problems))
