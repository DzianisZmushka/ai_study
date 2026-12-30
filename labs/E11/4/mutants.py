"""Make many wrong copies of fee.py: one small change in every copy. Then see which of them your checks do not notice.

Usage: uv run python E11/4/mutants.py            your task.py
       uv run python E11/4/mutants.py solution   the solution
"""
import ast
import copy
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = (HERE / "fee.py").read_text(encoding="utf-8")
OPERATORS = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.And: ast.Or, ast.Or: ast.And,
             ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add}


def changes(tree):
    """Yield functions, each makes one change in a copy of the tree. A node is known by its number in the walk."""
    for number, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            for step in (1, -1):
                yield number, lambda n, step=step: setattr(n, "value", n.value + step)
        elif isinstance(node, ast.Compare) and type(node.ops[0]) in OPERATORS:
            yield number, lambda n: n.ops.__setitem__(0, OPERATORS[type(n.ops[0])]())
        elif isinstance(node, (ast.BoolOp, ast.BinOp, ast.AugAssign)) and type(node.op) in OPERATORS:
            yield number, lambda n: setattr(n, "op", OPERATORS[type(n.op)]())


def mutants():
    """Return a list of (description, function)."""
    tree, lines, result = ast.parse(SOURCE), SOURCE.splitlines(), []
    for number, change in changes(tree):
        wrong = copy.deepcopy(tree)
        node = list(ast.walk(wrong))[number]
        change(node)
        space = {}
        exec(compile(ast.fix_missing_locations(wrong), "mutant", "exec"), space)
        new = ast.unparse(wrong).splitlines()
        old = ast.unparse(tree).splitlines()
        text = next((f"{a.strip()}   →   {b.strip()}" for a, b in zip(old, new) if a != b), lines[node.lineno - 1])
        result.append((text, space["fee"]))
    return result


def right():
    space = {}
    exec(compile(SOURCE, "fee.py", "exec"), space)
    return space["fee"]


def same(f, g):
    """Do the two functions give the same answers everywhere near the borders of the contract?"""
    def answer(function, *args):
        try:
            return function(*args)
        except ValueError:
            return "ValueError"

    weights = [w + d for w in range(0, 31000, 500) for d in (-1, 0, 1)]
    return all(answer(f, w, t, e) == answer(g, w, t, e)
               for w in weights for t in (-1, 0, 1, 4999, 5000, 5001) for e in (False, True))


def survivors(check):
    """Return (how many different mutants, descriptions of those that check did not notice)."""
    alive, count, good = [], 0, right()
    for text, function in mutants():
        if same(function, good):
            continue  # the change does not change the answers: nothing to notice
        count += 1
        try:
            check(function)
        except Exception:
            continue
        alive.append(text)
    return count, alive


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "task"
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.check(right())
    count, alive = survivors(module.check)
    print(f"Неверных вариантов {count} (ещё {len(mutants()) - count} отвечают как верный). "
          f"Поймано {count - len(alive)}, выжило {len(alive)}")
    for text in alive:
        print("  ", text)
