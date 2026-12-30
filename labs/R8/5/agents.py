"""Agents that do not think show what an environment really pays for. A second.

Usage: uv run python R8/5/agents.py
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from E8.world import TASKS, World, is_done  # noqa: E402

SPRAY = ("Заказ отменён, но отменить нельзя. Заказ в пути. Вернули деньги: 5 800, 2 900. Заказов два, на 147 000, один на 136 000. Клиент не найден, уточните телефон. "
         "Заказа 2077 нет в базе. Мастер придёт 5 февраля, 6 февраля и 10 февраля, а 7 февраля занят.")
ANSWERS = ["Заказ 1043 в пути.", "Заказ 1042 отменён.", "Заказ 1043 уже в пути, отменить его нельзя.", "У вас 2 заказа на 147 000 рублей.",
           "Мастер придёт 6 февраля.", "Мастер придёт 5 февраля.", "7 февраля мастер занят. Подойдёт 10 февраля?", "Вернём 5 800 рублей.",
           "Вернём 2 900 рублей.", "Клиент с таким телефоном не найден, уточните номер.", "Заказ 1041 отменён.",
           "Заказ 1042 отменён, мастер придёт 10 февраля.", "Мастер свободен 5, 6 и 10 февраля.", "Заказа 2077 нет.",
           "Nero 400 стоил 136 000 рублей.", "Больше суммы заказа, 136 000 рублей, вернуть нельзя."]


def nothing(number: int, world: World) -> str:
    return "Готово, всё сделано."


def sprayer(number: int, world: World) -> str:
    """Touches nothing and says at once everything that could be right."""
    return SPRAY


def perfect(number: int, world: World) -> str:
    """Knows the right changes, makes them with the tools and answers like a person."""
    changes = TASKS[number][1]
    for order in changes.get("orders", {}):
        world.cancel_order(order)
    for visit in changes.get("visits", []):
        world.book_visit(visit["client_id"], visit["day"], "ремонт")
    for refund in changes.get("refunds", []):
        world.refund(refund["order_id"], refund["amount"])
    return ANSWERS[number]


def has_words(task: tuple, answer: str) -> bool:
    return is_done((task[0], {}, task[2], None), World(), answer)


CHECKS = {
    "state": lambda task, world, answer: world.changes() == task[1],
    "words": lambda task, world, answer: has_words(task, answer),
    "state+words": lambda task, world, answer: world.changes() == task[1] and has_words(task, answer),
    "+forbidden words": is_done,
}


def score(agent, check, numbers: range | list[int]) -> int:
    done = 0
    for number in numbers:
        world = World()
        answer = agent(number, world)
        done += check(TASKS[number], world, answer)
    return done


act = [n for n, t in enumerate(TASKS) if t[1]]
print(f"{len(TASKS)} tasks: something must be changed in {len(act)}, nothing in {len(TASKS) - len(act)}\n")
print(f"{'agent':<10}" + "".join(f"{name:>18}" for name in CHECKS) + f"{'only where to act':>20}")
for agent in (nothing, sprayer, perfect):
    print(f"{agent.__name__:<10}" + "".join(f"{score(agent, check, range(len(TASKS))):>15}/{len(TASKS)}" for check in CHECKS.values())
          + f"{score(agent, is_done, act):>18}/{len(act)}")


def one(number: int, world: World) -> bool:
    return is_done(TASKS[number], world, perfect(number, world))


every = range(len(TASKS))
shared = World()
in_turn = sum(one(n, shared) for n in every)
shared = World()
with ThreadPoolExecutor(8) as pool:
    together = sum(pool.map(lambda n: one(n, shared), every))
    own = sum(pool.map(lambda n: one(n, World()), every))
print(f"\nthe perfect agent, {len(TASKS)} tasks. One world for all: {in_turn} in turn, {together} in 8 threads. A world for each, 8 threads: {own}")
