from __future__ import annotations

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class PFEAgentState(TypedDict):
    messages: Annotated[list, add_messages]
    session_id: str
    query: str
    language: str
    task_type: str
    context_text: str
    graph_summary: str
    mermaid: str
    plan: list[str]
    draft_answer: str
    citations: list[dict]
    graph_nodes: list[dict]
    graph_edges: list[dict]
    agent_trace: list[dict]
    critic_verdict: str
    critic_feedback: str
    iteration: int
    energy_analysis: dict
    tool_results: dict
