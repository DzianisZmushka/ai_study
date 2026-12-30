"""Make a description of a tool from a Python function, and check a call before it is executed. AI's version gives the model
nothing but names, and an error says only "TypeError".

describe(function) → {"type": "function", "function": {"name", "description", "parameters"}}
- description is the text of the docstring before the first line that starts with ":param", without spaces at the edges;
- every parameter needs a line ":param name: text"; the text is its "description"; no line: ValueError with the name;
- types: str → "string", int → "integer", float → "number", bool → "boolean", list[str] → {"type": "array", "items": {"type": "string"}};
  Literal["a", "b"] → {"type": "string", "enum": ["a", "b"]}; another type or no type: ValueError with the name of the parameter;
- "required": the parameters without a default value; "additionalProperties": False.

mistakes(arguments, tool) → a list of texts for the model, [] if everything is right. tool is the result of describe. In this order:
- for every required parameter that is absent: "нет аргумента NAME: DESCRIPTION"
- for every extra one: "лишний аргумент NAME, есть только: A, B" (all the parameters of the tool)
- a wrong type: "NAME: нужен TYPE, пришло VALUE", TYPE is the word of the schema, VALUE is repr. An integer is a good number, True is not a number;
- not in enum: "NAME: можно только A, B, пришло VALUE"
The parameters go in the order of the schema, the extra ones in the order of arguments.
"""
from collections.abc import Callable


def describe(function: Callable) -> dict:
    names = list(function.__annotations__)
    return {"type": "function", "function": {"name": function.__name__, "description": function.__doc__ or "",
                                             "parameters": {"type": "object", "properties": {n: {"type": "string"} for n in names}}}}


def mistakes(arguments: dict, tool: dict) -> list[str]:
    properties = tool["function"]["parameters"]["properties"]
    return [] if arguments.keys() == properties.keys() else ["wrong arguments"]
