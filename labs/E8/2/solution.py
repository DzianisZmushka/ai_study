import inspect
import re
from collections.abc import Callable
from typing import Literal, get_args, get_origin, get_type_hints

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}
PYTHON = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list}


def _type(name: str, hint) -> dict:
    if hint in TYPES:
        return {"type": TYPES[hint]}
    if hint == list[str]:
        return {"type": "array", "items": {"type": "string"}}
    if get_origin(hint) is Literal:
        return {"type": "string", "enum": list(get_args(hint))}
    raise ValueError(f"{name}: type {hint} is not supported")


def describe(function: Callable) -> dict:
    doc, hints = inspect.getdoc(function) or "", get_type_hints(function)
    texts = dict(re.findall(r"^:param (\w+): *(.+)$", doc, re.M))
    properties, required = {}, []
    for name, parameter in inspect.signature(function).parameters.items():
        if name not in texts:
            raise ValueError(f"{name}: no line ':param {name}:' in the docstring")
        properties[name] = {**_type(name, hints.get(name)), "description": texts[name].strip()}
        if parameter.default is parameter.empty:
            required.append(name)
    description = re.split(r"^:param", doc, maxsplit=1, flags=re.M)[0].strip()
    return {"type": "function", "function": {"name": function.__name__, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": required, "additionalProperties": False}}}


def mistakes(arguments: dict, tool: dict) -> list[str]:
    parameters = tool["function"]["parameters"]
    properties = parameters["properties"]
    result = [f"нет аргумента {n}: {properties[n]['description']}" for n in parameters["required"] if n not in arguments]
    result += [f"лишний аргумент {n}, есть только: {', '.join(properties)}" for n in arguments if n not in properties]
    for name, schema in properties.items():
        if name not in arguments:
            continue
        value, kind = arguments[name], schema["type"]
        if not isinstance(value, PYTHON[kind]) or isinstance(value, bool) and kind != "boolean":
            result.append(f"{name}: нужен {kind}, пришло {value!r}")
        elif "enum" in schema and value not in schema["enum"]:
            result.append(f"{name}: можно только {', '.join(schema['enum'])}, пришло {value!r}")
    return result
