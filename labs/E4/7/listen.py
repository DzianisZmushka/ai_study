"""Speech to text on CPU with faster-whisper. The first run downloads the model.

Usage: uv run --with faster-whisper --with "av<19" python E4/7/listen.py base|small|large-v3-turbo [terms]
"terms" passes a hint with the words of the factory. Your own file: listen.py small path/to/file.m4a
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

HINT = "Журнал цеха: насос, фильтр ФМ-12, датчик ПТ-100, склад Б, котёл, Ковалёв."
CRITICAL = ["не", "нет", "минус"]
size = sys.argv[1] if len(sys.argv) > 1 else "small"
model = WhisperModel(size, device="cpu", compute_type="int8")


def listen(path: Path) -> tuple[str, float, float]:
    started = time.perf_counter()
    segments, info = model.transcribe(str(path), language="ru", beam_size=5,
                                      initial_prompt=HINT if "terms" in sys.argv else None)
    text = " ".join(segment.text.strip() for segment in segments)  # the work happens here, in the loop
    return text, info.duration, time.perf_counter() - started


own = [Path(a) for a in sys.argv[2:] if a != "terms"]
for path in own:
    print(listen(path)[0])
if not own:
    results: dict[str, list[float]] = {}
    sound = work = 0.0
    for clip in json.loads((HERE / "audio" / "texts.json").read_text(encoding="utf-8")):
        text, duration, seconds = listen(HERE / "audio" / clip["file"])
        sound, work = sound + duration, work + seconds
        error = task.wer(clip["text"], text)
        results.setdefault(clip["kind"], []).append(error)
        print(f"{clip['file']} WER {error:.0%}  потеряно: {task.lost(clip['text'], text, CRITICAL)}\n   {text}")
    print(size, {kind: f"{sum(e) / len(e):.0%}" for kind, e in results.items()},
          f"{work / sound:.2f} с работы на 1 с звука")
