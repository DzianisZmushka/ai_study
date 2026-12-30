def ex(text, label="связь", source="real"):
    return {"text": text, "label": label, "source": source}


def test_norm(task):
    assert task.norm("  Нет  Wi-Fi!\n") == "нет wi fi"


def test_good_set(task):
    assert task.audit([ex("а"), ex("б", "оплата")], ["связь", "оплата"], [], least=1) == []


def test_repeats_and_disputes(task):
    golden = [ex("Нет связи"), ex("нет связи!"), ex("Верните деньги", "оплата"), ex("верните деньги", "другое")]
    assert task.audit(golden, ["связь", "оплата", "другое"], [], least=1) == [
        "повтор: нет связи!", "повтор: верните деньги", "спор: Верните деньги"]


def test_leak(task):
    assert task.audit([ex("Нет связи!")], ["связь"], ["нет связи"], least=1) == ["утечка: Нет связи!"]


def test_labels(task):
    golden = [ex("а"), ex("А"), ex("б", "свзь"), ex("в", "свзь")]
    assert task.audit(golden, ["связь", "тариф"], [], least=2) == [
        "повтор: А", "неизвестная метка: свзь", "мало связь: 1", "мало тариф: 0"]


def test_real(task):
    assert task.audit([ex("а"), ex("б", source="made"), ex("в", source="made")], ["связь"], [], least=1) == ["настоящих 1 из 3"]
    assert task.audit([ex("а"), ex("б", source="made")], ["связь"], [], least=1) == []
