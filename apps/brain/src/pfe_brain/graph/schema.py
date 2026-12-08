from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class EntityType(str, Enum):
    PROJECT = "Project"
    STACK = "Stack"
    PIPELINE = "Pipeline"
    DATASET = "Dataset"
    MODEL = "MLModel"
    TECH = "Technology"
    DELIVERABLE = "Deliverable"
    METRIC = "Metric"
    PERSON = "Person"


class GraphEntity(BaseModel):
    id: str
    name: str
    entity_type: EntityType
    description: str = ""
    properties: dict = Field(default_factory=dict)


class GraphRelation(BaseModel):
    subject_id: str
    predicate: str
    object_id: str
    weight: float = 1.0


class GraphNodeView(BaseModel):
    id: str
    name: str
    entity_type: str
    description: str = ""


class GraphEdgeView(BaseModel):
    source: str
    target: str
    predicate: str
    source_name: str = ""
    target_name: str = ""


class GraphSubgraph(BaseModel):
    nodes: list[GraphNodeView] = []
    edges: list[GraphEdgeView] = []
    mermaid: str = ""
    summary: str = ""


class AgentStep(BaseModel):
    agent: str
    action: str
    detail: str = ""
    status: str = "done"


class CriticVerdict(str, Enum):
    ACCEPT = "accept"
    REVISE = "revise"
    REJECT = "reject"
