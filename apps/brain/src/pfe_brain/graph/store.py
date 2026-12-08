from __future__ import annotations

from pfe_brain.graph.mermaid import render_subgraph
from pfe_brain.graph.schema import GraphEdgeView, GraphEntity, GraphNodeView, GraphRelation, GraphSubgraph


class ProjectGraph:
    """In-memory knowledge graph for PFE Smart Campus Energy."""

    def __init__(self) -> None:
        self.entities: dict[str, GraphEntity] = {}
        self.relations: list[GraphRelation] = []
        self._chunk_links: dict[str, list[str]] = {}

    def add_entity(self, entity: GraphEntity) -> None:
        self.entities[entity.id] = entity

    def add_relation(self, relation: GraphRelation) -> None:
        if relation.subject_id in self.entities and relation.object_id in self.entities:
            self.relations.append(relation)

    def link_chunk(self, chunk_id: str, entity_id: str) -> None:
        if entity_id in self.entities:
            self._chunk_links.setdefault(chunk_id, []).append(entity_id)

    def get_entity(self, entity_id: str) -> GraphEntity | None:
        return self.entities.get(entity_id)

    def find_by_name(self, query: str, limit: int = 8) -> list[GraphEntity]:
        q = query.lower()
        scored: list[tuple[float, GraphEntity]] = []
        for entity in self.entities.values():
            name_l = entity.name.lower()
            desc_l = entity.description.lower()
            score = 0.0
            if q in name_l or name_l in q:
                score += 2.0
            for token in q.split():
                if len(token) > 3 and (token in name_l or token in desc_l):
                    score += 0.5
            if score > 0:
                scored.append((score, entity))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:limit]]

    def neighbors(self, entity_id: str, hops: int = 1) -> GraphSubgraph:
        if entity_id not in self.entities:
            return GraphSubgraph()

        visited: set[str] = {entity_id}
        frontier = {entity_id}
        collected_edges: list[GraphRelation] = []

        for _ in range(hops):
            next_frontier: set[str] = set()
            for rel in self.relations:
                if rel.subject_id in frontier and rel.object_id not in visited:
                    collected_edges.append(rel)
                    next_frontier.add(rel.object_id)
                    visited.add(rel.object_id)
                elif rel.object_id in frontier and rel.subject_id not in visited:
                    collected_edges.append(rel)
                    next_frontier.add(rel.subject_id)
                    visited.add(rel.subject_id)
                elif rel.subject_id in frontier or rel.object_id in frontier:
                    collected_edges.append(rel)
            frontier = next_frontier

        nodes = [
            GraphNodeView(
                id=e.id,
                name=e.name,
                entity_type=e.entity_type.value,
                description=e.description[:200],
            )
            for eid in visited
            if (e := self.entities.get(eid))
        ]
        edges = []
        for rel in collected_edges:
            subj = self.entities.get(rel.subject_id)
            obj = self.entities.get(rel.object_id)
            if subj and obj:
                edges.append(
                    GraphEdgeView(
                        source=rel.subject_id,
                        target=rel.object_id,
                        predicate=rel.predicate,
                        source_name=subj.name,
                        target_name=obj.name,
                    )
                )

        mermaid = render_subgraph(nodes, edges, title="Sous-graphe projet")
        summary = self._summarize_subgraph(nodes, edges)
        return GraphSubgraph(nodes=nodes, edges=edges, mermaid=mermaid, summary=summary)

    def expand_from_query(self, query: str, hops: int = 2) -> GraphSubgraph:
        seeds = self.find_by_name(query, limit=4)
        if not seeds:
            return GraphSubgraph(summary="Aucune entité graphe trouvée pour cette requête.")

        all_nodes: dict[str, GraphNodeView] = {}
        all_edges: dict[tuple[str, str, str], GraphEdgeView] = {}

        for seed in seeds:
            sub = self.neighbors(seed.id, hops=hops)
            for n in sub.nodes:
                all_nodes[n.id] = n
            for e in sub.edges:
                all_edges[(e.source, e.target, e.predicate)] = e

        nodes = list(all_nodes.values())
        edges = list(all_edges.values())
        return GraphSubgraph(
            nodes=nodes,
            edges=edges,
            mermaid=render_subgraph(nodes, edges, title="Exploration graphe"),
            summary=self._summarize_subgraph(nodes, edges),
        )

    def describe_architecture(self) -> GraphSubgraph:
        from pfe_brain.graph.mermaid import ARCHITECTURE_DIAGRAM

        sub = self.expand_from_query("Smart Campus Energy stacks pipelines", hops=2)
        sub.mermaid = ARCHITECTURE_DIAGRAM
        return sub

    def subgraph_for_query(self, query: str, hops: int = 2, title: str = "") -> GraphSubgraph:
        sub = self.expand_from_query(query, hops=hops)
        if sub.nodes:
            sub.mermaid = render_subgraph(sub.nodes, sub.edges, title=title or f"Graphe: {query[:40]}")
        return sub

    def entity_ids_for_chunk(self, chunk_id: str) -> list[str]:
        return self._chunk_links.get(chunk_id, [])

    @property
    def stats(self) -> dict[str, int]:
        return {
            "entities": len(self.entities),
            "relations": len(self.relations),
            "chunk_links": sum(len(v) for v in self._chunk_links.values()),
        }

    def _summarize_subgraph(self, nodes: list[GraphNodeView], edges: list[GraphEdgeView]) -> str:
        if not nodes:
            return ""
        lines = [f"## Sous-graphe ({len(nodes)} noeuds, {len(edges)} relations)", ""]
        for n in nodes[:12]:
            lines.append(f"- **{n.name}** ({n.entity_type}): {n.description[:120]}")
        if edges:
            lines.append("\n### Relations")
            for e in edges[:15]:
                lines.append(f"- {e.source_name} --[{e.predicate}]--> {e.target_name}")
        return "\n".join(lines)
