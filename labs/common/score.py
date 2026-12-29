"""Run a prompt on labelled examples and count correct answers."""
import time

from common.llm import ask


def score(prompt, cases: list[dict], model: str = "", show_errors: bool = True, **params) -> float:
    """prompt(text) returns messages. An answer is correct only if it equals the label exactly."""
    params = {"temperature": 0, "max_tokens": 30} | params
    ask("Привет", model, max_tokens=1)  # load the model, so that loading is not measured
    started, right, errors = time.perf_counter(), 0, []
    for case in cases:
        got = ask(prompt(case["text"]), model, **params).strip()
        if got == case["label"]:
            right += 1
        else:
            errors.append(f"      {case['label']:<9} ответ: {got[:45]!r:<48} {case['text'][:60]}")
    seconds = (time.perf_counter() - started) / len(cases)
    print(f"   верно {right} из {len(cases)}, {seconds:.1f} с на запись")
    if show_errors:
        print("\n".join(errors))
    return right / len(cases)
