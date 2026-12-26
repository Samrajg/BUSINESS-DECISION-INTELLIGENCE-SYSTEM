from typing import Any, TypedDict


class InvestigationState(TypedDict):
    investigation_id: str
    objective: str
    constraints: str
    industry: str
    dataset_paths: dict[str, str]  # filename -> path
    profiles: list[dict[str, Any]]
    relationships: list[dict[str, Any]]
    kpis: dict[str, Any]
    anomalies: list[dict[str, Any]]
    segments: list[dict[str, Any]]
    root_causes: list[dict[str, Any]]
    strategies: list[dict[str, Any]]
    simulations: list[dict[str, Any]]
    critic_verdict: dict[str, Any]
    final_report: dict[str, Any]
    agent_trace: list[dict[str, Any]]
    loop_count: int
