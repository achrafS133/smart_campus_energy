"""Backward-compatible wrapper — delegates to MultiAgentEngine."""

from __future__ import annotations

from pfe_brain.agents.workflow import MultiAgentEngine
from pfe_brain.graph.retrieval import GraphRAGRetriever
from pfe_brain.llm.client import LLMClient
from pfe_brain.schemas import QueryResponse


class ProjectAnalyst:
    def __init__(self, retriever: GraphRAGRetriever, llm: LLMClient | None = None) -> None:
        from pfe_brain.config import get_settings

        self.engine = MultiAgentEngine(get_settings(), retriever)
        self.retriever = retriever
        self.llm = llm
        self.sessions = self.engine  # compat shim

    async def answer(self, query: str, session_id: str = "default", language: str = "fr") -> QueryResponse:
        return await self.engine.run(query=query, session_id=session_id, language=language)
