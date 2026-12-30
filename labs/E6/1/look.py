"""Real vectors of short phrases. Your task.py finds the neighbours. About 10 seconds."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import embed  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
PHRASES = ["под аппаратом лужа", "вода под кофемашиной", "верните деньги", "хочу оформить возврат", "замок на двери сломан",
           "старинный замок на холме", "крепость с башнями", "ключ не поворачивается", "машину можно вернуть", "машину нельзя вернуть"]
vectors = dict(zip(PHRASES, embed(PHRASES)))
print("чисел в векторе:", len(vectors[PHRASES[0]]), " первые пять:", [round(x, 3) for x in vectors[PHRASES[0]][:5]])
for phrase in PHRASES:
    print(f"{phrase:<26} →", ", ".join(f"{n} ({task.distance(vectors[phrase], vectors[n]):.2f})" for n in task.nearest(vectors, phrase, 3)))
