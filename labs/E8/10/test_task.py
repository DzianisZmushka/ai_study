import os

import pytest

POLICY = {"get_order": "allow", "cancel_order": "ask", "drop": "deny", "refund": {"max": {"amount": 3000}, "above": "ask"}}


@pytest.mark.parametrize("name, args, answer", [
    ("get_order", {}, "allow"), ("cancel_order", {}, "ask"), ("drop", {}, "deny"), ("new_tool", {}, "deny"),
    ("refund", {"amount": 3000}, "allow"), ("refund", {"amount": 3001}, "ask"), ("refund", {}, "deny"),
    ("refund", {"amount": "9000"}, "deny"), ("refund", {"amount": -500}, "deny"), ("refund", {"amount": True}, "deny"),
    ("refund", {"amount": float("nan")}, "deny")])
def test_decide(task, name, args, answer):
    assert task.decide(name, args, POLICY) == answer


def test_good_path(task, tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    assert task.safe_path(root, "a/../b.txt") == (root / "b.txt").resolve()


@pytest.mark.parametrize("name", ["../secret.txt", "a/../../secret.txt", "../data-old/x", "/etc/passwd", ".", ""])
def test_bad_path(task, tmp_path, name):
    root = tmp_path / "data"
    root.mkdir()
    with pytest.raises(PermissionError):
        task.safe_path(root, name)


def test_link_leads_out(task, tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    try:
        os.symlink(tmp_path, root / "link", target_is_directory=True)
    except OSError:  # Windows without the right to make links: a junction needs no rights
        import _winapi
        _winapi.CreateJunction(str(tmp_path), str(root / "link"))
    with pytest.raises(PermissionError):
        task.safe_path(root, "link/secret.txt")


@pytest.fixture
def box(task):
    time = [0]
    approvals = task.Approvals(lambda: time[0], ttl=600)
    return approvals, time


def test_approved_action_works_once(box):
    approvals, _ = box
    id = approvals.request("refund", {"order_id": 1, "amount": 5800})
    assert not approvals.use(id, "refund", {"order_id": 1, "amount": 5800}), "Ещё никто не подтвердил"
    approvals.approve(id)
    assert approvals.use(id, "refund", {"amount": 5800, "order_id": 1})
    assert not approvals.use(id, "refund", {"order_id": 1, "amount": 5800}), "Одно подтверждение, одно действие"


def test_other_arguments(box):
    approvals, _ = box
    args = {"order_id": 1, "amount": 100}
    id = approvals.request("refund", args)
    approvals.approve(id)
    args["amount"] = 90_000
    assert not approvals.use(id, "refund", args) and not approvals.use(id, "cancel_order", {"order_id": 1, "amount": 100})
    assert approvals.use(id, "refund", {"order_id": 1, "amount": 100})


def test_old_approval(box):
    approvals, time = box
    id = approvals.request("a", {})
    time[0] = 400
    approvals.approve(id)
    time[0] = 601
    assert not approvals.use(id, "a", {}), "Срок считается от запроса, а не от подтверждения"


def test_ids(box):
    approvals, _ = box
    ids = [approvals.request("a", {}) for _ in range(3)]
    approvals.approve(ids[0])
    assert approvals.use(ids[0], "a", {})
    ids.append(approvals.request("a", {}))
    assert len(set(ids)) == 4 and min(map(len, ids)) >= 16, "Номер не повторяется и не угадывается"
    with pytest.raises(KeyError):
        approvals.approve("нет такого")
    assert not approvals.use("нет такого", "a", {})
