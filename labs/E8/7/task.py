"""An MCP server for the shop of world.py. AI's server works in a demo; fix what is wrong with it.

make_server(world, can_write=False) → MCPServer named "barista" with the tools find_client(phone: str), get_order(order_id: int),
get_free_days(), and, only if can_write, cancel_order(order_id: int). They call the methods of world with the same names.
- every tool has a description, every parameter has a description in the schema (Annotated[int, Field(description="...")]);
- world answers a mistake with {"error": text}. The client must get is_error=True and this text: raise ToolError(text).
  The text of any other exception does not reach the model, the SDK hides it;
- the first three tools have ToolAnnotations(read_only_hint=True), cancel_order has destructive_hint=True;
- a resource "policy://refund" returns the text REFUND;
- nothing is printed to stdout: with the stdio transport stdout belongs to the protocol. Write notes to stderr.
"""
import sys
from pathlib import Path

from mcp.server import MCPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REFUND = "Вернуть товар можно в течение 14 дней. Открытые зёрна не возвращаем, кроме брака."


def make_server(world, can_write: bool = False) -> MCPServer:
    server = MCPServer("barista")

    @server.tool()
    def find_client(phone: str) -> dict:
        print("find_client", phone)
        return world.find_client(phone)

    @server.tool()
    def get_order(order_id: int) -> dict:
        print("get_order", order_id)
        order = world.get_order(order_id)
        if "error" in order:
            raise ValueError(order["error"])
        return order

    @server.tool()
    def get_free_days() -> list:
        return world.get_free_days()

    @server.tool()
    def cancel_order(order_id: int) -> dict:
        """Отменить заказ. Вызывай, только если can_write включён."""
        return world.cancel_order(order_id)

    return server


if __name__ == "__main__":
    from world import World

    make_server(World(), can_write="--write" in sys.argv).run()
