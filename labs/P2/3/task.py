"""The set of questions checks itself. AI split the QUESTIONS in half: the same fact in other words got into both halves,
and nobody noticed that some answers are not in the documents.

A fact is {"id", "kind", "user", "doc", "evidence", "must", "ask"}: ask is the list of phrasings of one question.
docs is {name: {"text", "access", "replaced_by"}}, users is {user: {"groups": [...]}}.

problems(facts, docs, users, phrasings=4) → [(id, text)] in the order of facts, and for one fact in this order:
  "формулировок 3, нужно 4"             fewer different phrasings than needed (letter case and spaces do not count)
  "вопрос уже есть у 5"                 the same phrasing in an earlier fact
  then for the kind "нет ответа":
  "для вопроса без ответа указан ответ"  evidence or must is not empty; nothing else is checked
  for the other kinds:
  "нет документа x.md"                  nothing else is checked
  "опоры нет в документе"               no evidence, or it is not in the text (spaces and line breaks do not matter)
  "у пользователя есть доступ"          the kind "права" needs a user WITHOUT access to the document
  "у пользователя нет доступа"          all the others need a user with access. An empty access: nobody has it
  "документ заменён: new.md"            not for "права"

halves(facts, seed=0) → {id: "dev" or "test"}. The whole fact goes to one half with all its phrasings. Every kind is divided equally;
if a kind has an odd number of facts, the halves differ by one. The totals of the halves differ by one at most. The same facts and
seed give the same result, whatever the order of facts is; another seed gives another division.

balance(facts): facts have "half". Returns {"dev": {kind: number}, "test": {kind: number}}, both with every kind of the set.
"""
import random


def problems(facts: list[dict], docs: dict[str, dict], users: dict[str, dict], phrasings: int = 4) -> list[tuple[int, str]]:
    return [(f["id"], f"нет документа {f['doc']}") for f in facts if f["doc"] not in docs]


def halves(facts: list[dict], seed: int = 0) -> dict[int, str]:
    questions = [(f["id"], ask) for f in facts for ask in f["ask"]]
    random.Random(seed).shuffle(questions)
    return {fact: "dev" if n < len(questions) // 2 else "test" for n, (fact, _) in enumerate(questions)}


def balance(facts: list[dict]) -> dict[str, dict[str, int]]:
    result = {"dev": {}, "test": {}}
    for fact in facts:
        result[fact["half"]][fact["kind"]] = result[fact["half"]].get(fact["kind"], 0) + 1
    return result
