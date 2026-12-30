"""Three ways to read a scan, the same documents. Run first: uv run python P1/7/scans.py

    uv run python P1/7/compare.py text          the clean text, the limit of the model
    uv run python P1/7/compare.py ocr raw       Tesseract reads the picture as it is, then the main model
    uv run python P1/7/compare.py ocr           the same, the picture is cleaned first
    uv run python P1/7/compare.py image         the model looks at the picture itself
    uv run python P1/7/compare.py               the report of all that is ready, no model

Add a number for fewer documents. Each way is 12 documents x 3 qualities, 10-20 minutes: leave it in the background.
"""
import base64
import io
import json
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageFilter
from scans import LEVELS, P1, SCANS, seeds

sys.path[:0] = [str(P1 / "6")]
from checks import more_checks  # noqa: E402
from run import SCHEMA, ask, load  # noqa: E402

RUNS = P1 / "data" / "runs"
WINDOWS = "C:/Program Files/Tesseract-OCR/tesseract.exe"
generator, pipeline, measure, task = load(2), load(3), load(5), load(7)


def clean(page: Image.Image) -> Image.Image:
    """Twice as large, the shadow divided out, the noise smoothed."""
    page = page.resize((page.width * 2, page.height * 2), Image.Resampling.LANCZOS)
    light = np.asarray(page.filter(ImageFilter.GaussianBlur(40)), dtype=float)
    pixels = np.asarray(page, dtype=float) / light * 235
    return Image.fromarray(pixels.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2))


def ocr(page: Image.Image) -> tuple[str, list]:
    """The text and the words with their confidence, from 0 to 100."""
    program = shutil.which("tesseract") or shutil.which(WINDOWS)
    if program is None:
        raise SystemExit("Tesseract не найден: как поставить, сказано в уроке P1.7. Без него работает: compare.py image")
    file = io.BytesIO()
    page.save(file, "PNG")
    done = subprocess.run([program, "-", "-", "-l", "rus", "--psm", "6", "tsv"], input=file.getvalue(), capture_output=True)
    if done.returncode:
        raise SystemExit(done.stderr.decode(errors="replace"))
    lines, words = {}, []
    for row in done.stdout.decode("utf-8").splitlines()[1:]:
        cells = row.split("\t")
        if cells[0] == "5" and cells[11].strip():  # 5 is a word
            lines.setdefault(tuple(cells[2:5]), []).append(cells[11])
            words.append((cells[11], float(cells[10])))
    return "\n".join(" ".join(line) for line in lines.values()), words


def extract(content) -> dict | None:
    messages = [{"role": "system", "content": pipeline.PROMPT}, {"role": "user", "content": content}]
    try:
        return json.loads(ask(messages, temperature=0, max_tokens=200, response_format={
            "type": "json_schema", "json_schema": {"name": "document", "strict": True, "schema": SCHEMA}}))
    except json.JSONDecodeError:
        return None


def verdict(row: dict, problems: list[str]) -> dict:
    row["problems"] = problems if row["fields"] else ["ответ модели не разобран"]
    row["status"] = "review" if row["problems"] else "auto"
    return row


def measure_way(way: str, n: int) -> None:
    raw = "raw" in sys.argv
    rows = []
    ask("Привет", max_tokens=1)  # load the model
    for level in LEVELS if way != "text" else ["clean"]:
        for seed in seeds(n):
            doc = generator.make(seed)
            started, words, text = time.perf_counter(), None, doc["text"]
            if way == "image":
                data = base64.b64encode((SCANS / f"{doc['id']}-{level}.jpg").read_bytes()).decode()
                content = [{"type": "text", "text": "Документ на картинке."},
                           {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}]
            else:
                if way == "ocr":
                    page = Image.open(SCANS / f"{doc['id']}-{level}.jpg")
                    text, words = ocr(page if raw else clean(page))
                content = text
            read = time.perf_counter() - started
            row = {"file": doc["id"], "level": level, "fields": extract(content), "text": None if way == "image" else text,
                   "words": words, "truth": doc["truth"], "traps": doc["traps"], "ocr_seconds": round(read, 2),
                   "seconds": round(time.perf_counter() - started, 1)}
            rows.append(row)
            print(level, doc["id"], row["fields"], f"{row['seconds']} с", flush=True)
    (RUNS / f"scan_{way}{'_raw' * raw}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def wrong(row: dict) -> list[str]:
    got = row["fields"] or {}
    return [name for name, value in row["truth"].items() if measure.kind(value, got.get(name)) != "right"]


def show(name: str, rows: list[dict]) -> None:
    for level in dict.fromkeys(r["level"] for r in rows):
        part = [r for r in rows if r["level"] == level]
        auto = [r for r in part if r["status"] == "auto"]
        hidden = [f"{r['file']} {','.join(wrong(r))}" for r in auto if wrong(r)]
        seconds = sum(r.get("seconds", 0) for r in part) / len(part)
        print(f"{name:<22}{level:<8}{sum(6 - len(wrong(r)) for r in part):>4}/{6 * len(part):<5}{sum(not wrong(r) for r in part):>4}/{len(part):<4}"
              f"{len(auto):>5}{len(hidden):>8}{seconds:>7.1f}  {'; '.join(hidden)}")


def without_text(fields: dict) -> list[str]:
    """For a picture there is nothing to compare the values with: empty fields, the sums and the format are left."""
    return [p for p in pipeline.check("", fields) if "нет в документе" not in p] + more_checks("", fields)


def report() -> None:
    ready = {way: json.loads(path.read_text(encoding="utf-8")) for way in ("text", "ocr_raw", "ocr", "image")
             if (path := RUNS / f"scan_{way}.json").exists()}
    print(f"{'путь':<22}{'скан':<8}{'поля верны':>9}{'док.':>8}{'auto':>6}{'скрыто':>8}{'с':>6}")
    for way, rows in ready.items():
        for row in rows:
            fields = row["fields"] or {}
            if way == "image":
                problems = without_text(fields)
            else:
                problems = pipeline.check(row["text"], fields) + more_checks(row["text"], fields)
            verdict(row, problems)
        show(way, rows)
        if way == "ocr":
            sure = [dict(r) for r in rows]
            for row in sure:
                verdict(row, row["problems"] + [f"{name}: плохо прочитано" for name in task.weak(row["fields"] or {}, row["words"])])
            show("ocr + уверенность", sure)
    if {"ocr", "image"} <= ready.keys():
        both = []
        for a, b in zip(ready["ocr"], ready["image"]):
            row = {**a, "seconds": a["seconds"] + b["seconds"], **task.merge(a["fields"], b["fields"])}
            both.append(verdict(row, row["problems"] + without_text(row["fields"])))
        show("два чтения", both)


if __name__ == "__main__":
    RUNS.mkdir(parents=True, exist_ok=True)
    way = next((a for a in sys.argv[1:] if a in ("text", "ocr", "image")), "")
    if way:
        measure_way(way, next((int(a) for a in sys.argv[1:] if a.isdigit()), 12))
    else:
        report()
