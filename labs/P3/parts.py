"""Paths, the base, the questions and the calls of the model. Used by the scripts of the project."""
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

P3 = Path(__file__).resolve().parent
sys.path.insert(0, str(P3.parent))
RAW, MART, RUNS = (P3 / "data" / name for name in ("clinic.db", "mart.db", "runs"))
TODAY = "2026-01-12"  # the day when the base was copied: the questions "last month" are asked on this day
LAYER = json.loads((P3 / "layer.json").read_text(encoding="utf-8"))


def load(step: int, name: str = "task"):
    """Your task.py of the step P3.<step>."""
    spec = importlib.util.spec_from_file_location(f"p3_{step}_{name}", P3 / str(step) / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def raw() -> Path:
    """clinic.db, the dirty base. It is made at the first call."""
    if not RAW.exists():
        spec = importlib.util.spec_from_file_location("p3_make_db", P3 / "make_db.py")
        maker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(maker)
        maker.make(RAW)
    return RAW


def clean() -> sqlite3.Connection:
    """A copy of the dirty base in memory with your views of P3.2. The file is not changed."""
    db, dirty = sqlite3.connect(":memory:"), sqlite3.connect(raw())
    dirty.backup(db)
    dirty.close()
    db.executescript(load(2).VIEWS)
    return db


def mart() -> Path:
    """mart.db by your make_mart of P3.5: only the clean data."""
    load(5).make_mart(raw(), load(2).VIEWS, MART)
    return MART


def questions(part: str = "") -> list[dict]:
    """part: "dev", "test" or "" for all."""
    rows = json.loads((P3 / "questions.json").read_text(encoding="utf-8"))
    return [q for q in rows if part in ("", q["set"])]
