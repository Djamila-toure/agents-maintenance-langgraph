"""Système multi-agents LangGraph : détection, diagnostic, plan d'action et validation humaine.

Toutes les données sont synthétiques.
"""
import random
import statistics
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict, total=False):
    machine: str
    readings: list[dict]
    anomalies: list[dict]
    diagnosis: str
    plan: str
    priority: str
    approved: bool
    ticket: dict


def simulate(fault: str | None = None, n: int = 60, seed: int = 42) -> list[dict]:
    """Relevés d'une pompe fictive ; la panne apparaît sur les 5 derniers points."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        row = {"temperature": rng.gauss(60, 1), "vibration": rng.gauss(2.0, 0.1), "pressure": rng.gauss(5.0, 0.05)}
        if i >= n - 5:
            if fault == "bearing":
                row["vibration"] += 1.5
                row["temperature"] += 8
            elif fault == "leak":
                row["pressure"] -= 1.0
        rows.append(row)
    return rows


def detector(state: State) -> State:
    """Agent 1 : z-score robuste (médiane et MAD) par rapport à la période de référence."""
    readings, anomalies = state["readings"], []
    for metric in readings[0]:
        reference = [r[metric] for r in readings[:-5]]
        median = statistics.median(reference)
        mad = statistics.median(abs(x - median) for x in reference) or 1e-9
        recent = statistics.mean(r[metric] for r in readings[-5:])
        score = 0.6745 * (recent - median) / mad
        if abs(score) > 3.5:
            anomalies.append({"metric": metric, "score": round(score, 1)})
    return {"anomalies": anomalies}


def diagnostician(state: State) -> State:
    """Agent 2 : règles métier explicites, faciles à vérifier."""
    signs = {(a["metric"], "up" if a["score"] > 0 else "down") for a in state["anomalies"]}
    if ("vibration", "up") in signs and ("temperature", "up") in signs:
        return {"diagnosis": "Usure probable d'un roulement", "priority": "haute"}
    if ("pressure", "down") in signs:
        return {"diagnosis": "Fuite probable sur le circuit", "priority": "haute"}
    return {"diagnosis": "Anomalie non identifiée", "priority": "moyenne"}


def planner(state: State) -> State:
    """Agent 3 : propose une intervention."""
    actions = {
        "Usure probable d'un roulement": "Contrôler et remplacer le roulement",
        "Fuite probable sur le circuit": "Isoler le circuit et vérifier les joints",
    }
    return {"plan": actions.get(state["diagnosis"], "Planifier une inspection visuelle")}


def approval(state: State) -> State:
    """Humain dans la boucle : le graphe s'arrête tant qu'un technicien n'a pas répondu."""
    decision = interrupt({"machine": state["machine"], "diagnosis": state["diagnosis"], "plan": state["plan"]})
    return {"approved": decision is True}


def executor(state: State) -> State:
    status = "ouvert" if state["approved"] else "rejeté"
    return {"ticket": {"machine": state["machine"], "action": state["plan"],
                       "priority": state["priority"], "status": status}}


def build_graph():
    graph = StateGraph(State)
    for node in (detector, diagnostician, planner, approval, executor):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "detector")
    graph.add_conditional_edges("detector", lambda s: "diagnostician" if s["anomalies"] else END,
                                ["diagnostician", END])
    graph.add_edge("diagnostician", "planner")
    graph.add_edge("planner", "approval")
    graph.add_edge("approval", "executor")
    graph.add_edge("executor", END)
    return graph.compile(checkpointer=InMemorySaver())


def main():
    graph = build_graph()
    config = {"configurable": {"thread_id": "demo"}}
    result = graph.invoke({"machine": "POMPE-07", "readings": simulate("bearing")}, config)
    if "__interrupt__" not in result:
        print("Aucune anomalie détectée.")
        return
    print("Proposition :", result["__interrupt__"][0].value)
    approved = input("Valider l'intervention ? (o/n) ").strip().lower() == "o"
    print("Ticket :", graph.invoke(Command(resume=approved), config)["ticket"])


if __name__ == "__main__":
    main()
