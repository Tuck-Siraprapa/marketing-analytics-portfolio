"""Offline review workflow. LangGraph controls flow. No external actions or model calls."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import threading
from typing import Literal, TypedDict
from uuid import uuid4

# The exercise uses only local traces.
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"
from langchain_core.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pypdf import PdfReader

FILES = Path(__file__).resolve().parent / "fixtures"
DOCUMENTS = ("tender", "bid", "delivery")
LOTS = ("LOT-01", "LOT-02", "LOT-03")
CLAUSES = {"R1", "R2", "T1", "T2", "B1", "B2"}
REPLAY = json.loads((FILES / "recorded.json").read_text(encoding="utf-8"))
CASES = (*LOTS, *REPLAY)
APPROVE, REFER = "approve", "refer"


class Conflict(ValueError):
    """A case is closed or its evidence prevents this action."""


@tool
def read_capacity(document: Literal["tender", "bid", "delivery"], lot: str) -> dict:
    """Find one storage lot in an allowlisted practice PDF and cite its page."""
    if document not in DOCUMENTS or lot not in LOTS:
        raise ValueError("Unknown source or lot")
    path = FILES / (document + ".pdf")
    pattern = re.compile(r"^" + re.escape(lot) + r" \| (NOT RECORDED|[1-9]\d* TB)$", re.M)
    matches = [(i, value) for i, page in enumerate(PdfReader(path).pages, 1)
               for value in pattern.findall(page.extract_text())]
    if len(matches) != 1:
        raise ValueError("Evidence unavailable or ambiguous")
    page, raw = matches[0]
    return {"document": document, "page": page, "tb": None if raw == "NOT RECORDED"
            else int(raw.split()[0]), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@tool
def compare_capacity(minimum: int | None, offered: int | None, received: int | None) -> dict:
    """Require a complete record, a compliant bid and an exact delivery match."""
    if None in (minimum, offered, received):
        return {"finding": "missing value", "eligible": False}
    if offered < minimum:
        return {"finding": "bid below minimum", "eligible": False}
    delta = received - offered
    return {"finding": "shortfall" if delta < 0 else "overage" if delta > 0 else "match",
            "delta_tb": delta, "eligible": delta == 0}


@tool
def read_recorded_choice(case: str) -> dict:
    """Read the selected clause and recorded check result, without scoring labels."""
    row = REPLAY[case]
    first, final = row["selected"], row["checked"]
    if first not in CLAUSES | {REFER} or final not in {first, REFER}:
        raise ValueError("A check may withhold a clause but cannot generate a new one")
    return {"selected": first, "checked": final, "language": case[:2]}


class State(TypedDict, total=False):
    case: str
    evidence: list
    result: dict
    trace: list
    decision: str
    read_source: bool


def extract(state):
    reads = [read_capacity.invoke({"document": d, "lot": state["case"]}) for d in DOCUMENTS]
    return {"evidence": reads, "trace": [{"step": "read_capacity", **item} for item in reads]}


def compare(state):
    nums = [item["tb"] for item in state["evidence"]]
    result = compare_capacity.invoke(dict(zip(("minimum", "offered", "received"), nums)))
    return {"result": result, "trace": state["trace"] + [{"step": "compare_capacity", **result}]}


def replay(state):
    row = read_recorded_choice.invoke({"case": state["case"]})
    if row["checked"] != REFER:
        finding = "clause retained"
    elif row["selected"] == REFER:
        finding = "lookup referred"
    else:
        finding = "check withheld clause"
    return {"evidence": [row], "result": {"finding": finding, "eligible": row["checked"] != REFER},
            "trace": [{"step": "read_recorded_choice", **row}]}


def route(state):
    return "reviewer" if state["result"]["eligible"] else "owner"


def choices(state):
    return [APPROVE, REFER] if state["result"]["eligible"] else [REFER]


def review(state):
    # LangGraph re-enters this node on resume. No side effects before the pause.
    desk = "reviewer" if state["result"]["eligible"] else (
        "procurement owner" if state["case"] in LOTS else "policy owner")
    answer = interrupt({"case": state["case"], "desk": desk, "finding": state["result"],
                        "evidence": state["evidence"], "allowed": choices(state)})
    if answer.get("action") not in choices(state) or answer.get("read_source") is not True:
        raise Conflict("Evidence check and a permitted action required")
    return {"decision": answer["action"], "read_source": True,
            "trace": state["trace"] + [{"step": "human_review", "desk": desk, **answer}]}


def build(checkpointer):
    graph = StateGraph(State)
    for label, node in (("read_pdfs", extract), ("compare", compare), ("replay", replay),
                        ("reviewer", review), ("owner", review)):
        graph.add_node(label, node)
    graph.add_conditional_edges(START, lambda s: "read_pdfs" if s["case"] in LOTS else "replay",
                                ["read_pdfs", "replay"])
    graph.add_edge("read_pdfs", "compare")
    for label in ("compare", "replay"):
        graph.add_conditional_edges(label, route, ["reviewer", "owner"])
    graph.add_edge("reviewer", END)
    graph.add_edge("owner", END)
    return graph.compile(checkpointer=checkpointer)


class Desk:
    """One process, one SQLite connection. Serializes writes for this small local demo."""
    def __init__(self, database=":memory:"):
        self.connection = sqlite3.connect(str(database), check_same_thread=False)
        self.graph = build(SqliteSaver(self.connection))
        self.lock = threading.RLock()

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    @staticmethod
    def config(key):
        return {"configurable": {"thread_id": key}}

    def start(self, case):
        if case not in CASES:
            raise KeyError("Unknown fixture")
        key = uuid4().hex
        with self.lock:
            self.graph.invoke({"case": case}, self.config(key))
            return self.read(key)

    def read(self, key):
        with self.lock:
            snap = self.graph.get_state(self.config(key))
            if not snap.values:
                raise KeyError("Unknown review")
            pause = next((x.value for task in snap.tasks for x in task.interrupts), None)
            return {"id": key, **snap.values, "pending": pause,
                    "status": "paused" if pause else "recorded"}

    def finish(self, key, action, read_source):
        with self.lock:
            before = self.read(key)
            if before["pending"] is None:
                raise Conflict("Already reviewed")
            if read_source is not True or action not in before["pending"]["allowed"]:
                raise Conflict("Check the evidence and choose a permitted action")
            self.graph.invoke(Command(resume={"action": action, "read_source": True}), self.config(key))
            return self.read(key)
