import pytest


def test_same_text(task):
    assert task.wer("Насос гудит, ещё течёт.", "насос гудит еще течет") == 0


def test_lost_word_does_not_spoil_the_rest(task):
    assert task.wer("линия три стоит с утра", "линия стоит с утра") == pytest.approx(1 / 5)


def test_extra_and_wrong_words(task):
    assert task.wer("насос гудит", "ну насос гудит") == pytest.approx(1 / 2)
    assert task.wer("насос гудит", "нанос гудит") == pytest.approx(1 / 2)
    assert task.wer("да", "нет нет нет") == 3, "Лишних слов может быть больше, чем слов в эталоне"


def test_no_words(task):
    with pytest.raises(ValueError):
        task.wer("...", "привет")


def test_lost_critical_words(task):
    assert task.lost("не включать до осмотра", "включать до осмотра", ["не", "до"]) == ["не"]
    assert task.lost("Не ходить, не трогать", "не ходить трогать", ["не"]) == ["не"], "«не» было два раза"
    assert task.lost("нет газа", "нету газа", ["нет", "не"]) == ["нет"], "«не» внутри слова — не отдельное слово"
