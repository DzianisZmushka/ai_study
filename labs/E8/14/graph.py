"""One step with a human in LangGraph: stop, restart of the program, resume. No model is needed.

uv run --with langgraph --with langgraph-checkpoint-sqlite python E8/14/graph.py          asks and stops
uv run --with langgraph --with langgraph-checkpoint-sqlite python E8/14/graph.py yes      resumes in a new process
"""
import sqlite3
import sys
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict, total=False):
    order_id: int
    amount: int
    result: str


def check(state: State) -> dict:
    print("check: runs once")
    return {"amount": 5800}


def approve(state: State) -> dict:
    print("approve: before interrupt")
    answer = interrupt({"action": "refund", "order_id": state["order_id"], "amount": state["amount"]})
    print("approve: after interrupt, answer:", answer)
    return {"result": "refund is done" if answer == "yes" else "refused"}


graph = StateGraph(State)
graph.add_node("check", check)
graph.add_node("approve", approve)
graph.add_edge(START, "check")
graph.add_edge("check", "approve")
graph.add_edge("approve", END)

file = Path(__file__).with_name("graph.db")
app = graph.compile(checkpointer=SqliteSaver(sqlite3.connect(file, check_same_thread=False)))
config = {"configurable": {"thread_id": "ticket-77"}}
if len(sys.argv) > 1:
    print(app.invoke(Command(resume=sys.argv[1]), config))
else:
    print(app.invoke({"order_id": 1044}, config)["__interrupt__"])
