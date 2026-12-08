from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    session_id: str = "default"
    language: str = "fr"


class Citation(BaseModel):
    source: str
    title: str
    excerpt: str
    score: float = 0.0


class GraphNodeOut(BaseModel):
    id: str
    name: str
    entity_type: str
    description: str = ""


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    predicate: str
    source_name: str = ""
    target_name: str = ""


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation] = []
    session_id: str
    model: str
    grounded: bool = True
    trace: list[str] = []
    task_type: str = "description"
    plan: list[str] = []
    critic_verdict: str = "accept"
    graph_mermaid: str = ""
    graph_nodes: list[dict] = []
    graph_edges: list[dict] = []
    energy_analysis: dict | None = None


class IngestRequest(BaseModel):
    uri: str
    title: str
    content: str


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    llm_configured: bool
    llm_provider: str
    llm_model: str
    active_preset_id: str = ""
    knowledge_chunks: int
    knowledge_sources: int
    graph_entities: int = 0
    graph_relations: int = 0
    nvidia_embed_configured: bool = False
    nvidia_safety_configured: bool = False
    embedding_backend: str = ""
    agents: list[str] = Field(
        default_factory=lambda: [
            "Orchestrator",
            "Tool Executor",
            "Memory Manager",
            "Graph Navigator",
            "Planner",
            "Critic",
        ]
    )


class GraphOverviewResponse(BaseModel):
    entities: int
    relations: int
    mermaid: str
    diagram_id: str = "architecture"
    diagrams: list[dict] = []
    sample_nodes: list[GraphNodeOut] = []


class DiagramResponse(BaseModel):
    id: str
    title: str
    mermaid: str


class ModelPresetOut(BaseModel):
    id: str
    title: str
    provider: str
    model: str
    description: str
    temperature: float
    top_p: float | None = None
    badge: str = ""
    available: bool = True
    active: bool = False


class ModelsListResponse(BaseModel):
    active_id: str
    llm_provider: str
    llm_model: str
    llm_configured: bool
    models: list[ModelPresetOut]


class ModelSelectRequest(BaseModel):
    preset_id: str = Field(..., min_length=1)


class ModelSelectResponse(BaseModel):
    status: str
    active_id: str
    llm_provider: str
    llm_model: str
    llm_configured: bool
    message: str = ""


class ReportRequest(BaseModel):
    question: str = ""
    answer: str = ""
    session_id: str = "default"
    model: str = ""
    task_type: str = ""
    critic_verdict: str = ""
    grounded: bool = True
    citations: list[Citation] = []


class CampusReportResponse(BaseModel):
    generated_at: str
    title: str
    subtitle: str
    period: str
    disclaimer: str
    energy: dict
    budget: dict
    savings: dict
    ml: dict
    buildings: list[dict]
    conclusion: dict
    branding: dict = {}
    loss_analysis: dict = {}
    recommendations: list[dict] = []
    charts: list[dict] = []
