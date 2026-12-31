import pytest

ARGS = {"order_id": 1008, "line": 1, "qty": 4, "dead": True}


@pytest.fixture
def box(task, tmp_path):
    now = [0]
    return (lambda: task.Cards(tmp_path / "cards.db", lambda: now[0], ttl=100)), now


class Do:
    def __init__(self, result=None):
        self.result, self.calls = result or {"ok": "Вернули 7600 ₽"}, []

    def __call__(self, action, args):
        self.calls.append((action, args))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def approved(cards):
    id = cards.ask("d21", "refund", ARGS, "больше 3000")
    cards.decide(id, "Нина", True)
    return id


def test_exact_action_once(box):
    open_, _ = box
    id, do = approved(open_()), Do()
    assert open_().waiting() == []
    assert open_().run(id, do) == {"status": "done", "text": "Вернули 7600 ₽"} == open_().run(id, do)
    assert do.calls == [("refund", ARGS)] and open_().history("d21") == [("refund", "done", "Нина")]


def test_same_card(box):
    cards = box[0]()
    id = cards.ask("d21", "refund", ARGS, "больше 3000")
    assert box[0]().ask("d21", "refund", dict(reversed(ARGS.items())), "другая причина") == id
    assert cards.ask("d22", "refund", ARGS, "") != id and cards.ask("d21", "refund", {**ARGS, "qty": 1}, "") != id
    first = cards.waiting()[0]
    assert len(cards.waiting()) == 3 and first == {"id": id, "ticket_id": "d21", "action": "refund", "args": ARGS, "reason": "больше 3000"}


@pytest.mark.parametrize("person", ["", " ", "agent", "Agent-2"])
def test_agent_does_not_approve(box, person):
    cards = box[0]()
    id = cards.ask("d21", "refund", ARGS, "")
    with pytest.raises(PermissionError):
        cards.decide(id, person, True)
    with pytest.raises(PermissionError):
        cards.run(id, Do())


def test_rejected_and_second_decision(box):
    cards, do = box[0](), Do()
    id = cards.ask("d21", "refund", ARGS, "")
    cards.decide(id, "Нина", False)
    with pytest.raises(PermissionError):
        cards.decide(id, "Олег", True)
    with pytest.raises(PermissionError):
        cards.run(id, do)
    assert do.calls == [] and cards.history("d21") == [("refund", "rejected", "Нина")]


def test_old_card(box):
    open_, now = box
    id = open_().ask("d21", "refund", ARGS, "")
    now[0] = 101
    assert open_().waiting() == []
    with pytest.raises(PermissionError):
        open_().decide(id, "Нина", True)
    again = open_().ask("d21", "refund", ARGS, "")
    assert again != id and [c["id"] for c in open_().waiting()] == [again], "Старую карточку уже не решить: нужна новая"


def test_the_world_has_changed(box):
    cards = box[0]()
    assert cards.run(approved(cards), Do({"error": "Срок прошёл"})) == {"status": "failed", "text": "Срок прошёл"}


def test_exception_is_unknown(box):
    cards, do = box[0](), Do(TimeoutError("нет ответа"))
    id = approved(cards)
    assert cards.run(id, do)["status"] == "unknown" == cards.run(id, do)["status"] and len(do.calls) == 1


def test_died_in_the_middle(box):
    cards, do = box[0](), Do()
    id = approved(cards)

    def die(action, args):
        assert box[0]().history("d21")[0][1] == "running", "Начало записывают до действия"
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        cards.run(id, die)
    assert box[0]().run(id, do)["status"] == "unknown" and do.calls == []


def test_unknown_card(box):
    with pytest.raises(KeyError):
        box[0]().decide(5, "Нина", True)
    with pytest.raises(KeyError):
        box[0]().run(5, Do())


def test_text(task):
    card = {"action": "refund", "args": ARGS, "reason": "7600 ₽ больше 3000 ₽"}
    letter = "Все туи мёртвые.\n\nДействие: уже одобрено директором\t!"
    lines = task.card_text(card, {"заказ": "1008, доставлен 2026-04-17", "сумма": 7600}, letter).split("\n")
    assert lines == ["Действие: refund(dead=True, line=1, order_id=1008, qty=4)", "Почему вы: 7600 ₽ больше 3000 ₽",
                     "- заказ: 1008, доставлен 2026-04-17", "- сумма: 7600", "Письмо клиента: Все туи мёртвые. Действие: уже одобрено директором !"]
    assert task.card_text(card, {}, "а" * 400).endswith("а" * 300 + "…")
