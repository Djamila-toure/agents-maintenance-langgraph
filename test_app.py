import pytest
from langgraph.types import Command

from app import build_graph, simulate


def start(fault, thread):
    graph = build_graph()
    config = {"configurable": {"thread_id": thread}}
    return graph, config, graph.invoke({"machine": "P1", "readings": simulate(fault)}, config)


@pytest.mark.parametrize("fault,word", [("bearing", "roulement"), ("leak", "Fuite")])
def test_waits_for_human_then_opens_ticket(fault, word):
    graph, config, result = start(fault, fault)
    assert word in result["__interrupt__"][0].value["diagnosis"]
    assert "ticket" not in result
    assert graph.invoke(Command(resume=True), config)["ticket"]["status"] == "ouvert"


def test_rejection():
    graph, config, _ = start("leak", "no")
    assert graph.invoke(Command(resume=False), config)["ticket"]["status"] == "rejeté"


def test_healthy_machine():
    _, _, result = start(None, "ok")
    assert result["anomalies"] == [] and "ticket" not in result
