from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from pfe_brain import __version__
from pfe_brain.agents.workflow import MultiAgentEngine
from pfe_brain.config import Settings, get_settings
from pfe_brain.graph.bootstrap import bootstrap_project_graph
from pfe_brain.graph.retrieval import GraphRAGRetriever
from pfe_brain.graph.store import ProjectGraph
from pfe_brain.knowledge.embeddings import EmbeddingService
from pfe_brain.knowledge.jury_pack import JURY_PROMPTS
from pfe_brain.knowledge.loader import load_project_knowledge
from pfe_brain.knowledge.store import KnowledgeStore
from pfe_brain.llm.registry import get_preset, preset_available, apply_preset
from pfe_brain.llm.runtime import list_presets, resolve_initial_settings, save_preset_id
from pfe_brain.reports.campus_daily import build_campus_report
from pfe_brain.reports.energy_analysis import build_energy_context, get_chart_bytes
from pfe_brain.reports.poster_export import generate_hd_poster, get_poster_bytes
from pfe_brain.reports.pdf_export import build_report_pdf
from pfe_brain.schemas import (
    DiagramResponse,
    GraphOverviewResponse,
    GraphNodeOut,
    HealthResponse,
    IngestRequest,
    ModelPresetOut,
    ModelSelectRequest,
    ModelSelectResponse,
    ModelsListResponse,
    CampusReportResponse,
    ReportRequest,
    QueryRequest,
    QueryResponse,
)

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


class AppState:
    base_settings: Settings
    settings: Settings
    active_preset_id: str
    store: KnowledgeStore
    project_graph: ProjectGraph
    embeddings: EmbeddingService
    retriever: GraphRAGRetriever
    engine: MultiAgentEngine
    seed_stats: dict

    def select_model(self, preset_id: str) -> ModelSelectResponse:
        preset = get_preset(preset_id)
        if not preset:
            raise HTTPException(status_code=404, detail=f"Unknown model preset: {preset_id}")

        base = self.base_settings
        if not preset_available(base, preset):
            raise HTTPException(
                status_code=400,
                detail=f"API key missing for provider '{preset.provider}'. Configure .env first.",
            )

        self.settings = apply_preset(base, preset)
        self.active_preset_id = preset_id
        self.engine = MultiAgentEngine(self.settings, self.retriever)
        save_preset_id(preset_id)

        return ModelSelectResponse(
            status="ok",
            active_id=preset_id,
            llm_provider=self.settings.llm_provider,
            llm_model=self.settings.active_llm_model,
            llm_configured=self.settings.llm_configured,
            message=f"Modele actif : {preset.title}",
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    base_settings = get_settings()
    effective_settings, preset_id = resolve_initial_settings(base_settings)
    state = AppState()
    state.base_settings = base_settings
    state.settings = effective_settings
    state.active_preset_id = preset_id
    state.store = KnowledgeStore()
    state.project_graph = bootstrap_project_graph()
    state.embeddings = EmbeddingService(effective_settings)
    logger.info("Loading PFE knowledge from %s", effective_settings.repo_root)
    state.seed_stats = await asyncio.to_thread(
        load_project_knowledge, state.store, state.embeddings, effective_settings
    )
    state.retriever = GraphRAGRetriever(
        state.store,
        state.project_graph,
        state.embeddings,
        top_k=effective_settings.retrieval_top_k,
        rerank_enabled=effective_settings.retrieval_rerank,
    )
    state.engine = MultiAgentEngine(effective_settings, state.retriever)
    app.state.pfe = state
    gstats = state.project_graph.stats
    logger.info(
        "PFE Brain v%s ready — %d chunks, graph: %d entities / %d relations, LLM: %s / %s",
        __version__,
        len(state.store.chunks),
        gstats["entities"],
        gstats["relations"],
        effective_settings.llm_provider,
        effective_settings.active_llm_model,
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Campus Energy Advisor",
        description="Enterprise multi-agent Graph-RAG for Smart Campus Energy",
        version=__version__,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        state: AppState = app.state.pfe
        g = state.project_graph.stats
        s = state.settings
        return HealthResponse(
            status="ok",
            app=s.app_name,
            version=__version__,
            llm_configured=s.llm_configured,
            llm_provider=s.llm_provider,
            llm_model=s.active_llm_model,
            active_preset_id=state.active_preset_id,
            knowledge_chunks=len(state.store.chunks),
            knowledge_sources=state.store.source_count,
            graph_entities=g["entities"],
            graph_relations=g["relations"],
            nvidia_embed_configured=s.nvidia_embed_configured,
            nvidia_safety_configured=s.nvidia_safety_configured,
            embedding_backend=state.embeddings.backend,
        )

    @app.get("/models", response_model=ModelsListResponse)
    async def list_models() -> ModelsListResponse:
        state: AppState = app.state.pfe
        s = state.settings
        return ModelsListResponse(
            active_id=state.active_preset_id,
            llm_provider=s.llm_provider,
            llm_model=s.active_llm_model,
            llm_configured=s.llm_configured,
            models=[ModelPresetOut(**item) for item in list_presets(state.base_settings, state.active_preset_id)],
        )

    @app.post("/models/select", response_model=ModelSelectResponse)
    async def select_model(body: ModelSelectRequest) -> ModelSelectResponse:
        state: AppState = app.state.pfe
        return state.select_model(body.preset_id)

    @app.get("/jury/prompts")
    async def jury_prompts() -> dict:
        return {"prompts": JURY_PROMPTS}

    @app.post("/report/conclusion", response_model=CampusReportResponse)
    async def report_conclusion(body: ReportRequest) -> CampusReportResponse:
        state: AppState = app.state.pfe
        s = state.settings
        report = build_campus_report(
            s,
            question=body.question,
            answer=body.answer,
            citations=[c.model_dump() for c in body.citations],
            model=body.model or s.active_llm_model,
            task_type=body.task_type,
            critic_verdict=body.critic_verdict,
            grounded=body.grounded,
        )
        if body.task_type == "energy_creative" and body.question:
            energy = build_energy_context(body.question, s)
            report["branding"] = energy.get("branding", {})
            report["loss_analysis"] = energy.get("loss_analysis", {})
            report["recommendations"] = energy.get("recommendations", [])
            report["charts"] = energy.get("charts", [])
        return CampusReportResponse(**report)

    @app.get("/report/daily", response_model=CampusReportResponse)
    async def report_daily() -> CampusReportResponse:
        state: AppState = app.state.pfe
        report = build_campus_report(state.settings)
        return CampusReportResponse(**report)

    @app.get("/report/energy")
    async def report_energy(q: str = "") -> dict:
        state: AppState = app.state.pfe
        return build_energy_context(q or "analyse campus energie 24h", state.settings)

    @app.get("/report/chart/{chart_id}.png")
    async def report_chart(chart_id: str) -> Response:
        data = get_chart_bytes(chart_id)
        if not data:
            raise HTTPException(status_code=404, detail="Chart not found or expired")
        return Response(content=data, media_type="image/png")

    @app.post("/report/pdf")
    async def report_pdf(body: ReportRequest) -> Response:
        state: AppState = app.state.pfe
        try:
            pdf_bytes = build_report_pdf(
                question=body.question,
                answer=body.answer,
                citations=[c.model_dump() for c in body.citations],
                model=body.model or state.settings.active_llm_model,
                task_type=body.task_type,
                critic_verdict=body.critic_verdict,
                grounded=body.grounded,
                settings=state.settings,
            )
        except Exception as exc:
            logger.exception("PDF export failed")
            raise HTTPException(status_code=500, detail=f"PDF export failed: {exc}") from exc
        fname = f"export-details-um6p-{body.session_id or 'report'}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    @app.get("/report/pdf/daily")
    async def report_pdf_daily() -> Response:
        state: AppState = app.state.pfe
        pdf_bytes = build_report_pdf(settings=state.settings)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="export-details-um6p-daily.pdf"'},
        )

    @app.post("/report/poster")
    async def report_poster(body: ReportRequest) -> dict:
        state: AppState = app.state.pfe
        if not body.question.strip():
            raise HTTPException(status_code=400, detail="question required for HD poster")
        try:
            return generate_hd_poster(body.question, body.answer, state.settings, dpi=200)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get("/report/poster/{poster_id}.png")
    async def report_poster_png(poster_id: str) -> Response:
        data = get_poster_bytes(poster_id)
        if not data:
            raise HTTPException(status_code=404, detail="Poster not found or expired")
        return Response(content=data, media_type="image/png")

    @app.get("/graph", response_model=GraphOverviewResponse)
    async def graph_overview(diagram: str = "architecture") -> GraphOverviewResponse:
        from pfe_brain.graph.mermaid import DIAGRAM_CATALOG, get_diagram

        state: AppState = app.state.pfe
        title, mermaid = get_diagram(diagram)
        if not mermaid:
            arch = state.project_graph.describe_architecture()
            mermaid = arch.mermaid
            diagram = "architecture"
        sample = [
            GraphNodeOut(id=n.id, name=n.name, entity_type=n.entity_type, description=n.description)
            for n in state.project_graph.describe_architecture().nodes[:12]
        ]
        g = state.project_graph.stats
        catalog = [{"id": k, "title": v[0]} for k, v in DIAGRAM_CATALOG.items()]
        return GraphOverviewResponse(
            entities=g["entities"],
            relations=g["relations"],
            mermaid=mermaid,
            diagram_id=diagram,
            diagrams=catalog,
            sample_nodes=sample,
        )

    @app.get("/graph/{diagram_id}", response_model=DiagramResponse)
    async def graph_diagram(diagram_id: str) -> DiagramResponse:
        from pfe_brain.graph.mermaid import get_diagram

        title, mermaid = get_diagram(diagram_id)
        if not mermaid:
            state: AppState = app.state.pfe
            sub = state.project_graph.subgraph_for_query(diagram_id, hops=2)
            return DiagramResponse(id=diagram_id, title=f"Graphe: {diagram_id}", mermaid=sub.mermaid)
        return DiagramResponse(id=diagram_id, title=title, mermaid=mermaid)

    @app.post("/query", response_model=QueryResponse)
    async def query(body: QueryRequest) -> QueryResponse:
        state: AppState = app.state.pfe
        return await state.engine.run(
            query=body.query,
            session_id=body.session_id,
            language=body.language,
        )

    @app.post("/query/stream")
    async def query_stream(body: QueryRequest) -> StreamingResponse:
        state: AppState = app.state.pfe

        async def generate():
            queue: asyncio.Queue[dict] = asyncio.Queue()

            async def trace_hook(agent: str, action: str, status: str = "done", step: int | None = None) -> None:
                payload: dict = {"event": "agent", "agent": agent, "action": action, "status": status}
                if step is not None:
                    payload["step"] = step
                await queue.put(payload)

            task = asyncio.create_task(
                state.engine.run(
                    query=body.query,
                    session_id=body.session_id,
                    language=body.language,
                    trace_hook=trace_hook,
                )
            )

            while not task.done():
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=0.3)
                    yield f"data: {json.dumps(item)}\n\n"
                except asyncio.TimeoutError:
                    continue

            while not queue.empty():
                item = await queue.get()
                yield f"data: {json.dumps(item)}\n\n"

            try:
                response = await task
            except Exception as exc:
                logger.exception("Query stream failed")
                response = QueryResponse(
                    answer=(
                        "Le pipeline multi-agent a rencontre une erreur. "
                        "Verifiez qu'Ollama est demarre (ollama serve) ou qu'une cle LLM cloud est configuree."
                    ),
                    session_id=body.session_id,
                    model=state.settings.active_llm_model,
                    grounded=False,
                    trace=[f"error: {exc}"],
                    task_type="error",
                )
            payload = {"event": "complete", **response.model_dump()}
            yield f"data: {json.dumps(payload)}\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    @app.post("/ingest/document")
    async def ingest_document(body: IngestRequest) -> dict:
        state: AppState = app.state.pfe
        from pfe_brain.knowledge.chunker import chunk_text

        chunks = chunk_text(body.content)
        ids = []
        for chunk in chunks:
            vec = state.embeddings.embed_passage(chunk)
            cid = state.store.upsert(body.uri, body.title, chunk, vec)
            ids.append(cid)
            for entity in state.project_graph.find_by_name(chunk, limit=3):
                state.project_graph.link_chunk(cid, entity.id)
        return {"status": "ingested", "chunk_count": len(ids), "chunk_ids": ids}

    @app.post("/knowledge/reload")
    async def reload_knowledge() -> dict:
        state: AppState = app.state.pfe
        stats = await asyncio.to_thread(
            load_project_knowledge, state.store, state.embeddings, state.settings
        )
        state.seed_stats = stats
        return {"status": "reloaded", **stats, **state.project_graph.stats}

    @app.get("/")
    async def root():
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return RedirectResponse("/docs")

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    return app


def run() -> None:
    import os
    import socket
    import sys

    import uvicorn

    settings = get_settings()
    port = settings.api_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            print(f"\n  PFE Brain is ALREADY running on http://localhost:{port}/")
            print(f"  Open that URL in your browser.")
            print(f"  To restart: .\\scripts\\stop.ps1  then start again.\n")
            sys.exit(0)

    use_reload = os.getenv("API_RELOAD", "false").lower() in ("1", "true", "yes")
    print(f"Starting PFE Brain on http://localhost:{port}/")
    uvicorn.run(
        "pfe_brain.api.main:create_app",
        factory=True,
        host=settings.api_host,
        port=port,
        reload=use_reload,
    )


if __name__ == "__main__":
    run()
