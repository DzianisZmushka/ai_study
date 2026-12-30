import random

A, B, C = b"abc"


def test_words_weigh_as_often_as_they_are_met(task):
    text = " zq" * 5 + " ab cab dab"
    # in the text: space+z and z+q are met 5 times, a+b 3 times
    assert task.train(text, 257) == [(ord(" "), ord("z"))], "Слово, которое встретилось 5 раз, весит 5, а не 1"


def test_learning_by_hand(task):
    merges = task.train("abab abab abab", 258)
    assert merges == [(A, B), (256, 256)], "Сначала a+b, затем ab+ab"


def test_equal_counts_take_the_smaller_pair(task):
    # b+c is met first, but space+a and a+b are met as often: 2 times
    assert task.train("bc bc ab ab", 257) == [(ord(" "), A)], "При равном счёте берётся меньшая пара"


def test_stops_when_nothing_repeats(task):
    assert task.train("abc", 300) == []


def test_merges_go_in_the_learned_order(task):
    merges = [(B, C), (A, B)]
    assert task.encode("abc", merges) == [A, 256], "b+c выучена раньше, чем a+b: должно быть a · bc"
    assert task.encode("abab", [(A, B), (256, 256)]) == [257]


def test_nothing_is_merged_across_words(task):
    merges = [(A, ord(" "))]
    assert task.encode("a b", merges) == [A, ord(" "), B], "Пробел относится к следующему слову"


def test_russian_letter_split_between_tokens(task):
    assert task.decode(list("ж".encode()), []) == "ж", "Буква из двух байтов пришла двумя токенами"
    text = "Накладная №4417 — «жёлтый» 🙂\n\n  конец"
    merges = task.train(text * 2, 280)
    assert task.decode(task.encode(text, merges), merges) == text


def test_broken_bytes_do_not_raise(task):
    assert task.decode([0xD0], []) == "�"


def test_real_text(task):
    from R3.corpus import read

    text = read()[0][:60000]
    merges = task.train(text, 400)
    assert len(merges) == 144
    sample = read()[1][:5000]
    ids = task.encode(sample, merges)
    assert task.decode(ids, merges) == sample
    assert len(ids) < 0.72 * len(sample), f"Токенов {len(ids)} на {len(sample)} символов: многовато"
    random.seed(0)
    word = "".join(random.choices("абвгд", k=50))
    assert task.decode(task.encode(word, merges), merges) == word
