import sys
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REFUND = "Вернуть товар можно в течение 14 дней. Открытые зёрна не возвращаем, кроме брака."
READ = ToolAnnotations(read_only_hint=True)
OrderId = Annotated[int, Field(description="номер заказа, четыре цифры, например 1040")]


def _checked(result):
    if isinstance(result, dict) and "error" in result:
        raise ToolError(result["error"])
    return result


def make_server(world, can_write: bool = False) -> MCPServer:
    server = MCPServer("barista", instructions="Клиенты, заказы и выезды мастера компании «Бариста».")

    @server.tool(annotations=READ)
    def find_client(phone: Annotated[str, Field(description="телефон, как написал клиент")]) -> dict:
        """Найти клиента по телефону. Возвращает client_id, имя, город и тариф."""
        print("find_client", file=sys.stderr)  # no phone: a log is not a place for personal data
        return _checked(world.find_client(phone))

    @server.tool(annotations=READ)
    def get_order(order_id: OrderId) -> dict:
        """Один заказ по номеру. Статусы: new, sent (в пути), delivered, cancelled."""
        return _checked(world.get_order(order_id))

    @server.tool(annotations=READ)
    def get_free_days() -> list:
        """Свободные дни мастера, даты ГГГГ-ММ-ДД."""
        return world.get_free_days()

    if can_write:
        @server.tool(annotations=ToolAnnotations(destructive_hint=True))
        def cancel_order(order_id: OrderId) -> dict:
            """Отменить заказ. Только для статуса new и только по просьбе клиента."""
            return _checked(world.cancel_order(order_id))

    @server.resource("policy://refund")
    def refund() -> str:
        """Правила возврата."""
        return REFUND

    return server


if __name__ == "__main__":
    from world import World

    make_server(World(), can_write="--write" in sys.argv).run()
