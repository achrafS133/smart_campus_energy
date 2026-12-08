from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from pfe_brain.agents.roles.critic import evaluate_answer
from pfe_brain.agents.roles.orchestrator import classify_task
from pfe_brain.agents.roles.planner import PLANNER_PROMPTS, build_llm, heuristic_answer
from pfe_brain.agents.state import PFEAgentState
from pfe_brain.config import Settings
from pfe_brain.graph.retrieval import GraphRAGRetriever
from pfe_brain.graph.schema import AgentStep, CriticVerdict, GraphSubgraph
from pfe_brain.llm.safety import check_prompt_safety
from pfe_brain.schemas import Citation, QueryResponse

logger = logging.getLogger(__name__)
MAX_ITERATIONS = 2

NODE_STREAM_META: dict[str, tuple[int, str]] = {
    "orchestrator": (0, "Orchestrator"),
    "tool_executor": (1, "Tool Executor"),
    "memory_manager": (2, "Memory Manager"),
    "graph_navigator": (3, "Graph Navigator"),
    "planner": (4, "Planner"),
    "critic": (5, "Critic"),
}

TraceHook = Callable[[str, str, str, int | None], Awaitable[None] | None]


class MultiAgentEngine:
    """LangGraph multi-agent loop: Orchestrator → Memory → Graph → Planner → Critic."""

    def __init__(self, settings: Settings, retriever: GraphRAGRetriever) -> None:
        self.settings = settings
        self.retriever = retriever
        self.graph = self._build()

    def _trace_step(self, state: PFEAgentState, agent: str, action: str, detail: str = "") -> list[dict]:
        trace = list(state.get("agent_trace", []))
        trace.append(AgentStep(agent=agent, action=action, detail=detail).model_dump())
        return trace

    def _build(self):
        workflow = StateGraph(PFEAgentState)
        workflow.add_node("orchestrator", self.orchestrator)
        workflow.add_node("tool_executor", self.tool_executor)
        workflow.add_node("memory_manager", self.memory_manager)
        workflow.add_node("graph_navigator", self.graph_navigator)
        workflow.add_node("planner", self.planner)
        workflow.add_node("critic", self.critic)

        workflow.set_entry_point("orchestrator")
        workflow.add_conditional_edges(
            "orchestrator",
            self._route_after_orchestrator,
            {"tools": "tool_executor", "rag": "memory_manager"},
        )
        workflow.add_edge("tool_executor", "memory_manager")
        workflow.add_edge("memory_manager", "graph_navigator")
        workflow.add_edge("graph_navigator", "planner")
        workflow.add_edge("planner", "critic")
        workflow.add_conditional_edges(
            "critic",
            self._route_after_critic,
            {"revise": "planner", "finish": END},
        )
        return workflow.compile()

    def _route_after_orchestrator(self, state: PFEAgentState) -> Literal["tools", "rag"]:
        if state.get("task_type") == "action":
            return "tools"
        # Also run tools when NL clearly matches an action even if classified elsewhere.
        from pfe_brain.tools.executor import detect_tools

        if detect_tools(state.get("query", "")):
            return "tools"
        return "rag"

    async def tool_executor(self, state: PFEAgentState) -> dict:
        from pfe_brain.tools.executor import execute_tools_for_query, format_tool_context

        payload = execute_tools_for_query(state["query"])
        tool_block = format_tool_context(payload)
        detail = ",".join(payload.get("tools") or ["none"])
        return {
            "tool_results": payload,
            "context_text": (state.get("context_text") or "") + ("\n\n" + tool_block if tool_block else ""),
            "agent_trace": self._trace_step(state, "Tool Executor", "function_call", detail),
        }

    async def orchestrator(self, state: PFEAgentState) -> dict:
        task_type, plan = classify_task(state["query"])
        return {
            "task_type": task_type,
            "plan": plan,
            "iteration": state.get("iteration", 0),
            "agent_trace": self._trace_step(state, "Orchestrator", "classify_task", f"type={task_type}"),
        }

    async def memory_manager(self, state: PFEAgentState) -> dict:
        citations, subgraph = self.retriever.retrieve(state["query"])
        context = self.retriever.build_context(citations, subgraph)

        # Preserve tool-execution context injected upstream.
        prior = (state.get("context_text") or "").strip()
        if prior:
            context = prior + "\n\n" + context

        energy_analysis: dict = {}
        task_type = state.get("task_type", "")
        if task_type == "energy_creative":
            from pfe_brain.reports.energy_analysis import build_energy_context

            energy_analysis = build_energy_context(state["query"], self.settings)
            context = energy_analysis.get("context_text", "") + "\n\n" + context

        timings = getattr(self.retriever, "last_timings", {}) or {}
        timing_detail = ""
        if timings:
            timing_detail = (
                f" · vec={timings.get('vector_ms')}ms"
                f" rerank={timings.get('rerank_ms')}ms"
            )

        return {
            "context_text": context,
            "energy_analysis": energy_analysis,
            "citations": [c.model_dump() for c in citations],
            "graph_nodes": [n.model_dump() for n in subgraph.nodes],
            "graph_edges": [e.model_dump() for e in subgraph.edges],
            "graph_summary": subgraph.summary,
            "mermaid": subgraph.mermaid,
            "agent_trace": self._trace_step(
                state,
                "Memory Manager",
                "hybrid_retrieval+rerank",
                f"{len(citations)} docs, {len(subgraph.nodes)} nodes{timing_detail}",
            ),
        }

    async def graph_navigator(self, state: PFEAgentState) -> dict:
        from pfe_brain.graph.mermaid import (
            ARCHITECTURE_DIAGRAM,
            ML_COMPARISON_DIAGRAM,
            render_subgraph,
        )

        task = state.get("task_type", "description")
        query = state["query"]

        if task == "architecture":
            arch = self.retriever.graph.describe_architecture()
            return {
                "context_text": state.get("context_text", "") + "\n\n" + arch.summary,
                "graph_summary": state.get("graph_summary", "") + "\n" + arch.summary,
                "mermaid": ARCHITECTURE_DIAGRAM,
                "agent_trace": self._trace_step(state, "Graph Navigator", "architecture_diagram", "full PFE"),
            }

        if task == "ml_analysis":
            return {
                "mermaid": ML_COMPARISON_DIAGRAM,
                "agent_trace": self._trace_step(state, "Graph Navigator", "ml_comparison_diagram", "10 models"),
            }

        if task == "energy_creative":
            from pfe_brain.graph.mermaid import ENERGY_FLOW_DIAGRAM

            return {
                "mermaid": ENERGY_FLOW_DIAGRAM,
                "agent_trace": self._trace_step(
                    state, "Graph Navigator", "energy_flow_diagram", "consumption + loss"
                ),
            }

        if task == "graph_explore":
            sub = self.retriever.graph.subgraph_for_query(query, hops=2, title="Exploration graphe")
            return {
                "graph_nodes": [n.model_dump() for n in sub.nodes],
                "graph_edges": [e.model_dump() for e in sub.edges],
                "graph_summary": sub.summary,
                "mermaid": sub.mermaid,
                "agent_trace": self._trace_step(state, "Graph Navigator", "subgraph", f"{len(sub.nodes)} nodes"),
            }

        # description — styled query subgraph
        nodes_raw = state.get("graph_nodes", [])
        edges_raw = state.get("graph_edges", [])
        if nodes_raw:
            from pfe_brain.graph.schema import GraphEdgeView, GraphNodeView

            nodes = [GraphNodeView(**n) for n in nodes_raw if isinstance(n, dict)]
            edges = [GraphEdgeView(**e) for e in edges_raw if isinstance(e, dict)]
            mermaid = render_subgraph(nodes, edges, title="Contexte requête")
            return {"mermaid": mermaid, "agent_trace": self._trace_step(state, "Graph Navigator", "styled_subgraph", "")}

        return {"agent_trace": self._trace_step(state, "Graph Navigator", "skip", "no nodes")}

    async def planner(self, state: PFEAgentState) -> dict:
        iteration = state.get("iteration", 0) + 1
        task_type = state.get("task_type", "description")
        system_prompt = PLANNER_PROMPTS.get(task_type, PLANNER_PROMPTS["description"])

        user_content = f"## Contexte\n{state.get('context_text', '')}\n\n## Question\n{state['query']}"
        if state.get("critic_feedback"):
            user_content += f"\n\n## Feedback Critic (réviser)\n{state['critic_feedback']}"

        safe, refusal = await check_prompt_safety(state["query"], self.settings)
        if not safe and refusal:
            return {
                "draft_answer": refusal,
                "iteration": iteration,
                "agent_trace": self._trace_step(state, "Planner", "content_safety_block", "unsafe"),
            }

        if self.settings.llm_configured:
            try:
                llm = build_llm(self.settings)
                response = await llm.ainvoke(
                    [
                        SystemMessage(content=system_prompt),
                        HumanMessage(content=user_content),
                    ]
                )
                answer = str(response.content).strip()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Planner LLM failed: %s", exc)
                answer, _ = heuristic_answer(state["query"], state.get("context_text", ""), task_type)
        else:
            answer, _ = heuristic_answer(state["query"], state.get("context_text", ""), task_type)

        if task_type == "energy_creative" and state.get("energy_analysis"):
            from pfe_brain.reports.poster_export import embed_grounded_devi_in_answer

            answer = embed_grounded_devi_in_answer(answer, state["energy_analysis"])

        return {
            "draft_answer": answer,
            "iteration": iteration,
            "agent_trace": self._trace_step(state, "Planner", "synthesize", f"iter={iteration}"),
        }

    async def critic(self, state: PFEAgentState) -> dict:
        subgraph = GraphSubgraph(
            nodes=[],  # simplified for critic
            edges=[],
            summary=state.get("graph_summary", ""),
        )
        if state.get("graph_nodes"):
            from pfe_brain.graph.schema import GraphEdgeView, GraphNodeView

            subgraph.nodes = [GraphNodeView(**n) for n in state["graph_nodes"] if isinstance(n, dict)]
            subgraph.edges = [GraphEdgeView(**e) for e in state.get("graph_edges", []) if isinstance(e, dict)]

        verdict, feedback = evaluate_answer(
            state.get("draft_answer", ""),
            state.get("context_text", ""),
            subgraph=subgraph,
            task_type=state.get("task_type", "description"),
        )
        return {
            "critic_verdict": verdict.value,
            "critic_feedback": feedback,
            "agent_trace": self._trace_step(state, "Critic", "evaluate", verdict.value),
        }

    def _route_after_critic(self, state: PFEAgentState) -> Literal["revise", "finish"]:
        if (
            state.get("critic_verdict") == CriticVerdict.REVISE.value
            and state.get("iteration", 0) < MAX_ITERATIONS
        ):
            return "revise"
        return "finish"

    async def run(
        self,
        query: str,
        session_id: str = "default",
        language: str = "fr",
        trace_hook: TraceHook | None = None,
    ) -> QueryResponse:
        async def trace(agent: str, action: str, status: str = "done", step: int | None = None) -> None:
            if trace_hook:
                result = trace_hook(agent, action, status, step)
                if result is not None:
                    await result

        initial: PFEAgentState = {
            "messages": [],
            "session_id": session_id,
            "query": query,
            "language": language,
            "task_type": "",
            "context_text": "",
            "graph_summary": "",
            "mermaid": "",
            "plan": [],
            "draft_answer": "",
            "citations": [],
            "graph_nodes": [],
            "graph_edges": [],
            "agent_trace": [],
            "critic_verdict": "",
            "critic_feedback": "",
            "iteration": 0,
            "energy_analysis": {},
            "tool_results": {},
        }

        final: dict = dict(initial)

        async for chunk in self.graph.astream(initial):
            for node_name, output in chunk.items():
                if not isinstance(output, dict):
                    continue
                final.update(output)
                meta = NODE_STREAM_META.get(node_name)
                if not meta:
                    continue
                step_idx, agent_label = meta
                detail = ""
                trace_list = output.get("agent_trace") or final.get("agent_trace") or []
                if trace_list and isinstance(trace_list[-1], dict):
                    detail = trace_list[-1].get("detail", "")
                action = trace_list[-1].get("action", node_name) if trace_list else node_name
                msg = f"{action}" + (f" — {detail}" if detail else "")
                await trace(agent_label, msg, "done", step_idx)

        citations = [Citation(**c) for c in final.get("citations", []) if isinstance(c, dict)]
        trace_steps = [
            f"{t.get('agent', '?')}: {t.get('action', '')} — {t.get('detail', '')}"
            for t in final.get("agent_trace", [])
            if isinstance(t, dict)
        ]

        return QueryResponse(
            answer=final.get("draft_answer", ""),
            citations=citations,
            session_id=session_id,
            model=self.settings.active_llm_model,
            grounded=final.get("critic_verdict") == CriticVerdict.ACCEPT.value,
            trace=trace_steps,
            task_type=final.get("task_type", "description"),
            plan=final.get("plan", []),
            critic_verdict=final.get("critic_verdict", "accept"),
            graph_mermaid=final.get("mermaid", ""),
            graph_nodes=final.get("graph_nodes", []),
            graph_edges=final.get("graph_edges", []),
            energy_analysis=final.get("energy_analysis") or None,
        )
