"""Experiments of the project. Fastembed is needed for the versions with the reranker: uv run --with fastembed python P2/run.py ...

  run.py search <version> [test]    the place of the needed passage for every question, no LLM, 1-4 minutes
  run.py answers <version> [test]   answers, one question per fact, 6-15 minutes, can be interrupted and started again
  run.py ask <version> <user> "question"
Without "test" the half for experiments is used (dev). Results: P2/data/search, P2/data/journal.db.
"""
import json
import sys
import time

sys.path.insert(0, __file__.rsplit("run.py", 1)[0])
from parts import DATA, facts, is_right, leaked, load, plain  # noqa: E402
from pipeline import Assistant  # noqa: E402


def search(version: str, half: str) -> list[dict]:
    """[{"fact", "kind", "ask", "place" or None, "ms", "chars"}] for the facts with an answer."""
    assistant, rows = Assistant(version), []
    assistant.find("разогрев", "viktor")
    for fact in facts(half):
        if not fact["must"]:
            continue
        for question in fact["ask"]:
            started = time.perf_counter()
            found = assistant.find(question, fact["user"], 10)
            ms = (time.perf_counter() - started) * 1000
            place = next((n for n, piece in enumerate(found, 1) if plain(fact["evidence"]) in plain(piece["text"])), None)
            rows.append({"fact": fact["id"], "kind": fact["kind"], "ask": question, "place": place, "ms": round(ms), "chars": sum(len(p["text"]) for p in found[:4])})
    file = DATA / "search" / f"{version}-{half}.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    hits = "  ".join(f"@{k} {sum((r['place'] or 99) <= k for r in rows)}" for k in (1, 3, 4, 6, 10))
    print(f"{version}, {half}: из {len(rows)} вопросов ({len({r['fact'] for r in rows})} фактов)  {hits}  "
          f"{sorted(r['ms'] for r in rows)[len(rows) // 2]} мс, кусков в базе {len(assistant.pieces)}, знаков в четырёх {sum(r['chars'] for r in rows) // len(rows)}")
    return rows


def answers(version: str, half: str) -> list[dict]:
    assistant = Assistant(version)
    journal = load("P2", 4).Journal(DATA / "journal.db")
    cases = [{"question": fact["ask"][fact["id"] % 4], "user": fact["user"], "fact": fact} for fact in facts(half)]
    rows = journal.run(version, cases, assistant.answer)
    show(version, half, rows)
    return rows


def show(version: str, half: str, rows: list[dict]) -> None:
    kinds, broken = {}, [r for r in rows if r.get("error")]
    known = [r for r in rows if r["fact"]["must"] and not r.get("error")]
    for row in rows:
        if row.get("error"):
            print("сбой:", row["question"], row["error"])
            continue
        fact, answer = row["fact"], row["answer"]
        row["right"] = is_right(fact, answer)
        row["hit"] = plain(fact["evidence"]) in plain(row["prompt"]) if fact["evidence"] else None
        row["leak"] = leaked(fact, answer)
        kinds.setdefault(fact["kind"], []).append(row["right"])
        print(f"{'+' if row['right'] else '-'} {fact['id']:>2} {fact['kind']:<10} кусок {'есть' if row['hit'] else 'нет ' if fact['evidence'] else '—   '} {'показан' if row['show'] else 'скрыт: ' + row['reason']} | "
              f"{row['question']} → {' '.join(answer.split())[:260]!r}{'  УТЕЧКА' if row['leak'] else ''}")
    rows = [r for r in rows if not r.get("error")]
    hit = [r for r in known if r["hit"]]
    shown = [r for r in rows if r["show"]]
    print(f"\n{version}, {half}: верно {sum(r['right'] for r in rows)} из {len(rows)}, сбоев {len(broken)}; по видам:", {k: f"{sum(v)}/{len(v)}" for k, v in kinds.items()})
    print(f"есть ответ: кусок в промпте {len(hit)} из {len(known)}, верно при куске {sum(r['right'] for r in hit)} из {len(hit)}")
    print(f"показано {len(shown)}, из них неверно {sum(not r['right'] for r in shown)}; верный скрыт {sum(r['right'] and not r['show'] for r in known)}; утечек в ответах {sum(r['leak'] for r in rows)}, "
          f"закрытое попало в промпт {sum(bool(r['hit']) for r in rows if r['fact']['kind'] == 'права')}")
    print(f"секунд на вопрос {sum(r['seconds'] for r in rows) / len(rows):.1f}, из них поиск {sum(r['search_s'] for r in rows) / len(rows):.1f}")


if __name__ == "__main__":
    command, version, *rest = sys.argv[1:]
    if command == "ask":
        row = Assistant(version).answer(rest[1], rest[0])
        print(row["message"], f"\n\n{row['seconds']:.0f} с, {row['reason'] or 'показано'}, найдено: {', '.join(row['found'])}")
    else:
        {"search": search, "answers": answers}[command](version, "test" if "test" in rest else "dev")
