"""The queue of cards for an employee in Claude Desktop, over MCP. Only reading: a decision is made by a button, not by a model.

    uv run python P4/server.py            the client starts it itself, see E8.7
"""
import sys
import time
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts import DATA, part  # noqa: E402

READ = ToolAnnotations(read_only_hint=True)


def make_server(open_cards) -> MCPServer:
    """open_cards() opens the queue: every tool runs in its own thread, and a connection of SQLite cannot go from one to another."""
    server = MCPServer("gryadka", instructions="Очередь карточек магазина «Грядка»: что агент просит разрешить. Решение принимает сотрудник в своей программе.")

    @server.tool(annotations=READ)
    def waiting_cards() -> list[dict]:
        """Карточки, которые ждут решения: действие, аргументы, причина. Старые первыми."""
        return open_cards().waiting()

    @server.tool(annotations=READ)
    def ticket_history(ticket_id: Annotated[str, Field(description="номер обращения, например d21")]) -> list[list]:
        """Что уже решали по обращению: действие, статус, кто решил."""
        found = [list(row) for row in open_cards().history(ticket_id)]
        if not found:
            raise ToolError(f"По обращению {ticket_id} карточек не было.")
        return found

    return server


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    make_server(lambda: part(5).Cards(DATA / "cards.db", time.time)).run()
