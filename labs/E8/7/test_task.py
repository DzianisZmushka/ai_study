import asyncio
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from world import World  # noqa: E402


def talk(server, action):
    async def go():
        async with Client(server) as client:
            return await action(client)

    return asyncio.run(go())


def tools(server):
    return {t.name: t for t in talk(server, lambda c: c.list_tools()).tools}


def test_writing_is_off_by_default(task):
    assert set(tools(task.make_server(World()))) == {"find_client", "get_order", "get_free_days"}
    assert "cancel_order" in tools(task.make_server(World(), can_write=True))


def test_descriptions(task):
    for tool in tools(task.make_server(World(), can_write=True)).values():
        assert tool.description, f"{tool.name}: нет описания"
        for name, schema in tool.input_schema["properties"].items():
            assert schema.get("description"), f"{tool.name}: параметр {name} без описания"


def test_annotations(task):
    found = tools(task.make_server(World(), can_write=True))
    assert all(found[n].annotations and found[n].annotations.read_only_hint for n in ("find_client", "get_order", "get_free_days"))
    assert found["cancel_order"].annotations.destructive_hint


@pytest.mark.parametrize("name, arguments, text", [
    ("get_order", {"order_id": 2077}, "Заказа 2077 нет"), ("find_client", {"phone": "123"}, "попроси клиента уточнить"),
    ("cancel_order", {"order_id": 1043}, "Предложи возврат")])
def test_model_sees_the_mistake(task, name, arguments, text):
    r = talk(task.make_server(World(), can_write=True), lambda c: c.call_tool(name, arguments))
    assert r.is_error and text in r.content[0].text, r.content[0].text


def test_work(task):
    world = World()
    r = talk(task.make_server(world, can_write=True), lambda c: c.call_tool("cancel_order", {"order_id": 1042}))
    assert not r.is_error and world.orders[1042]["status"] == "cancelled"


def test_resource(task):
    r = talk(task.make_server(World()), lambda c: c.read_resource("policy://refund"))
    assert r.contents[0].text == task.REFUND


def test_stdout_is_clean(task, capsys):
    server = task.make_server(World())
    talk(server, lambda c: c.call_tool("get_order", {"order_id": 1040}))
    talk(server, lambda c: c.call_tool("find_client", {"phone": "+7 900 111-22-33"}))
    assert capsys.readouterr().out == "", "В stdout идёт только протокол"


def test_real_process(task):
    r = talk(StdioServerParameters(command=sys.executable, args=[task.__file__]), lambda c: c.call_tool("get_order", {"order_id": 1040}))
    assert "Nero 400" in r.content[0].text
