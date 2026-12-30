TOOLS = ["find", "orders", "days", "book"]


def step(id, tool="find", needs=(), **args):
    return {"id": id, "tool": tool, "args": args, "needs": list(needs)}


GOOD = [step("a", phone="+7"), step("d", "days"), step("b", "orders", ["a"], client="$a.client_id"),
        step("c", "book", ["a", "d"], client="$a.client_id", days="$d")]


def test_good_plan(task):
    assert task.check_plan(GOOD, TOOLS) == []
    assert task.waves(GOOD) == [["a", "d"], ["b", "c"]]


def test_order_of_the_text_does_not_matter(task):
    assert task.waves(GOOD[::-1]) == [["d", "a"], ["c", "b"]]


def test_empty_and_long(task):
    assert task.check_plan([], TOOLS) == ["пустой план"]
    assert task.check_plan([step(str(i)) for i in range(4)], TOOLS, limit=3) == ["шагов 4, можно не больше 3"]


def test_mistakes(task):
    plan = [step("a"), step("a", "delete_all"), step("b", "orders", ["x"], client="$y.id"), step("c", "book", [], client="$a.id")]
    assert task.check_plan(plan, TOOLS) == ["повтор id: a", "a: нет инструмента delete_all", "b: нет шага x", "b: нет шага y", "c: берёт $a, но не ждёт его"]


def test_circle(task):
    plan = [step("a"), step("b", needs=["c"]), step("c", needs=["b", "a"]), step("d", needs=["c"])]
    assert task.check_plan(plan, TOOLS) == ["круг: b, c, d"]


def test_fill(task):
    results = {"a": {"client_id": 101, "name": "$"}, "d": ["05", "06"]}
    assert task.fill({"client": "$a.client_id", "days": "$d", "n": 5, "many": ["$a.client_id", "x"], "in": {"id": "$a.client_id"}}, results) == {
        "client": 101, "days": ["05", "06"], "n": 5, "many": [101, "x"], "in": {"id": 101}}
