from langgraph.graph import END, StateGraph

from app.agents.nodes import (
    anomaly_node,
    critic_node,
    data_intelligence_node,
    orchestrator_node,
    performance_node,
    root_cause_node,
    should_continue_after_critic,
    strategy_sim_node,
)
from app.agents.state import InvestigationState


def build_investigation_graph():
    graph = StateGraph(InvestigationState)

    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("data_intelligence", data_intelligence_node)
    graph.add_node("performance", performance_node)
    graph.add_node("anomaly", anomaly_node)
    graph.add_node("root_cause", root_cause_node)
    graph.add_node("strategy_sim", strategy_sim_node)
    graph.add_node("critic", critic_node)

    graph.set_entry_point("orchestrator")
    graph.add_edge("orchestrator", "data_intelligence")
    graph.add_edge("data_intelligence", "performance")
    graph.add_edge("performance", "anomaly")
    graph.add_edge("anomaly", "root_cause")
    graph.add_edge("root_cause", "strategy_sim")
    graph.add_edge("strategy_sim", "critic")

    graph.add_conditional_edges(
        "critic",
        should_continue_after_critic,
        {
            "orchestrator": "orchestrator",
            "end": END,
        },
    )

    return graph.compile()


investigation_graph = build_investigation_graph()
