import random
import subprocess
import sys
import time
import zlib

import numpy as np
import pytest

WORDS = ["счет", "оплата", "договор", "клиент", "склад", "возврат", "отдел", "заявка", "номер", "срок", "акт", "товар"]


def document(rng, length=120):
    return " ".join(rng.choice(WORDS) + str(rng.randrange(300)) for _ in range(length))


def edited(text, rng, changes):
    words = text.split()
    for i in rng.sample(range(len(words)), changes):
        words[i] = "правка" + str(rng.randrange(10**6))
    return " ".join(words)


def test_signature_estimates_jaccard(task):
    rng = random.Random(1)
    for changes in (1, 5, 15):
        a = document(rng)
        b = edited(a, rng, changes)
        a, b = task.shingles(a), task.shingles(b)
        truth, estimate = task.jaccard(a, b), float((task.signature(a) == task.signature(b)).mean())
        assert estimate == pytest.approx(truth, abs=0.17), f"Настоящая близость {truth:.2f}, по подписи {estimate:.2f}"


def test_signature_after_restart(task):
    code = ("import importlib.util as u,sys;s=u.spec_from_file_location('m',sys.argv[1]);m=u.module_from_spec(s);"
            "s.loader.exec_module(m);print([int(v) for v in m.signature({'счет не оплачен'})])")
    first, second = (subprocess.run([sys.executable, "-c", code, task.__file__], capture_output=True, text=True, check=True).stdout
                     for _ in range(2))
    assert first == second, "После перезапуска Python подпись того же текста другая"


def test_copies_are_dropped(task):
    rng = random.Random(2)
    docs = [document(rng) for _ in range(6)]
    copy = docs[0].upper().replace(" ", ",  ")
    assert task.deduplicate([*docs, copy, edited(docs[1], rng, 2), edited(docs[2], rng, 40)]) == [0, 1, 2, 3, 4, 5, 8], (
        "Копия в другом регистре и копия с двумя правками лишние, документ с сорока правками новый")


def test_only_kept_documents_count(task):
    rng = random.Random(3)
    a = document(rng)
    words = a.split()
    b = " ".join(words[12:] + document(rng, 12).split())
    c = " ".join(b.split()[12:] + document(rng, 12).split())
    ab, bc, ac = (task.jaccard(task.shingles(x), task.shingles(y)) for x, y in ((a, b), (b, c), (a, c)))
    assert ab >= 0.75 and bc >= 0.75 and ac < 0.75, "Данные теста"
    assert task.deduplicate([a, b, c]) == [0, 2], "c похож только на выброшенный b, поэтому остается"


def test_speed(task):
    """600 документов: не дольше, чем 20 раз посчитать для них подписи на 112 чисел. Перебор всех пар выходит в сотни раз дольше"""
    rng = random.Random(4)
    docs = [document(rng, 60) for _ in range(600)]
    numbers = np.random.default_rng(0).integers(1, 2**31, 112, dtype=np.uint64)
    start = time.perf_counter()
    for text in docs:
        (np.array([zlib.crc32(w.encode()) for w in text.split()], dtype=np.uint64)[:, None] * numbers).min(axis=0)
    unit = time.perf_counter() - start
    start = time.perf_counter()
    assert len(task.deduplicate(docs)) == 600
    spent = time.perf_counter() - start
    assert spent < 20 * unit, f"{spent:.2f} с, а подписи считаются за {unit:.3f} с: похоже, сравниваются все пары"


def test_leak_inside_a_page(task):
    rng = random.Random(5)
    exam = [document(rng, 20) for _ in range(4)]
    train = [document(rng) for _ in range(20)] + [document(rng, 50) + " " + exam[2].upper() + "! " + document(rng, 50)]
    train.append(" ".join(exam[1].split()[:10]) + " " + document(rng, 30))
    assert task.leaked(exam, train) == [1, 2], "Вопрос 2 процитирован внутри страницы, от вопроса 1 взяты десять слов подряд"
