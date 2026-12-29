"""Run an exercise and its tests. Used by the browser worker and by tools/check.py."""
import contextlib
import io
import json
import traceback


def _error(exc):
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename in ("solution.py", "tests.py")]
    line = getattr(exc, "lineno", None) if isinstance(exc, SyntaxError) else None
    mine = [f for f in frames if f.filename == "solution.py"]
    if mine:
        line = mine[-1].lineno
    where = f" (строка {line})" if line else ""
    return f"{type(exc).__name__}: {exc}{where}"


def run(code, tests=""):
    out, results, error = io.StringIO(), [], None
    ns = {"__name__": "exercise"}
    with contextlib.redirect_stdout(out):
        try:
            exec(compile(code, "solution.py", "exec"), ns)
            exec(compile(tests, "tests.py", "exec"), ns)
        except BaseException as exc:
            error = _error(exc)
        if error is None:
            for name, fn in [(k, v) for k, v in ns.items() if k.startswith("test_") and callable(v)]:
                item = {"name": (fn.__doc__ or name).strip(), "ok": True, "message": ""}
                try:
                    fn()
                except AssertionError as exc:
                    item.update(ok=False, message=str(exc) or "Условие не выполнено")
                except BaseException as exc:
                    item.update(ok=False, message=_error(exc))
                results.append(item)
    return json.dumps({"out": out.getvalue(), "error": error, "results": results}, ensure_ascii=False)
