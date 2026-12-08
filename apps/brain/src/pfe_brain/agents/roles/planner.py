from __future__ import annotations

from langchain_openai import ChatOpenAI

from pfe_brain.config import Settings


def build_llm(settings: Settings) -> ChatOpenAI:
    opts = settings.llm_request_options()
    provider = settings.llm_provider.lower()
    if provider == "nvidia":
        return ChatOpenAI(
            model=settings.active_llm_model,
            api_key=settings.nvidia_api_key or "not-set",
            base_url=settings.nvidia_base_url,
            **opts,
        )
    if provider == "ollama":
        return ChatOpenAI(
            model=settings.active_llm_model,
            api_key=settings.ollama_api_key or "ollama",
            base_url=settings.ollama_base_url,
            **opts,
        )
    if provider == "openrouter":
        return ChatOpenAI(
            model=settings.active_llm_model,
            api_key=settings.openrouter_api_key or "not-set",
            base_url=settings.openrouter_base_url,
            default_headers={
                "HTTP-Referer": settings.openrouter_site_url,
                "X-Title": settings.openrouter_app_name,
            },
            **opts,
        )
    return ChatOpenAI(
        model=settings.active_llm_model,
        api_key=settings.openai_api_key or "not-set",
        base_url=settings.openai_base_url,
        **opts,
    )


PLANNER_PROMPTS = {
    "action": (
        "Vous etes l'agent Operateur MLOps d'OMEGA OS. "
        "Le contexte contient des resultats d'outils (trigger_retrain, send_slack_alert, get_system_health). "
        "Resumez clairement ce qui a ete execute, le statut (ok/echec), et les prochaines actions. "
        "Ne pretendtez pas qu'une action a reussi si le JSON indique ok=false. "
        "Ton operationnel, concis, sans emoji. Structure : Action, Resultat, Suivi."
    ),
    "architecture": (
        "Vous etes l'agent Architecte du programme Smart Campus Energy (UMI/UM6P). "
        "Produisez une analyse structuree des pipelines, stacks et flux de donnees. "
        "Appuyez chaque affirmation sur le contexte fourni. Citez les sources [1], [2]. "
        "Ton professionnel, sans emoji. Sections : Vue d'ensemble, Composants, Flux, Conclusion."
    ),
    "ml_analysis": (
        "Vous etes l'agent Analyste ML. Comparez les modeles avec les metriques exactes du contexte "
        "(MAPE, WAPE, RMSE). Justifiez le deploiement LightGBM campus en production (WAPE ~2,07 %). "
        "Mentionnez XGBoost notebook (2,09 %), drift PSI et Cloud Run si pertinent. "
        "Ton formel, factuel. Structure : Methodologie, Resultats, Decision de production."
    ),
    "description": (
        "Vous etes l'agent Conseiller Projet. Redigez une presentation professionnelle pour jury : "
        "objectifs, perimetre, jumeau numerique, resultats, livrables. "
        "Ton corporate. Structure : Contexte, Approche, Resultats, Perspectives."
    ),
    "graph_explore": (
        "Vous etes l'agent Analyste Graphe. Decrivez les entites et relations du sous-graphe. "
        "Expliquez les liens PART_OF, USES, TRAINS, PRODUCES de maniere hierarchique. "
        "Ton technique professionnel."
    ),
    "energy_creative": (
        "Vous etes Campus Energy Advisor — assistant creatif et analyste energetique du PFE "
        "'Smart Campus Energy' d'Achraf ER-RAHOUTI (UMI Meknes / UM6P Benguerir, 2025-2026).\n\n"
        "Structure OBLIGATOIRE de la reponse :\n"
        "1. **Synthese poetique / devi** (4 vers en francais).\n"
        "   - Si le contexte contient une ligne **Date ISO :**, le premier vers DOIT commencer par "
        "« Sur [date exacte du contexte], » (ex. Sur 15 fevrier 2025,).\n"
        "   - Sinon, s'inspirer uniquement de la periode (matin/soir), du departement et de la meteo — "
        "sans inventer de date calendaire.\n"
        "2. **En-tete projet** — rappeler Smart Campus Energy, Campus Energy Advisor, UMI & UM6P, "
        "Achraf ER-RAHOUTI.\n"
        "3. **Analyse energetique detaillee** — utiliser UNIQUEMENT les chiffres du contexte "
        "(kWh, kW, °C, % humidite, MAD, pertes %). Preciser la periode et le departement analyses.\n"
        "4. **Bilan des pertes** — expliquer HVAC, pic, veille, anomalies avec les kWh exacts.\n"
        "5. **Graphiques** — mentionner que les graphiques consommation / pertes / economies "
        "sont affiches sous la reponse.\n"
        "6. **Recommandations concretes** — lister les actions d'economie avec kWh et MAD estimes.\n"
        "7. **Conclusion** — vision economiste : combien on perd, combien on peut economiser.\n\n"
        "Ton : creatif mais rigoureux, chiffres exacts du contexte, pas d'invention de metriques."
    ),
}


def heuristic_answer(query: str, context_text: str, task_type: str) -> tuple[str, list[str]]:
    plan = [
        "Orchestrator - classification",
        "Memory Manager - retrieval hybride",
        "Graph Navigator - expansion graphe",
        "Planner - synthese",
    ]
    if task_type == "energy_creative" and "Pertes :" in (context_text or ""):
        from pfe_brain.reports.energy_analysis import build_energy_context
        from pfe_brain.reports.poster_export import build_grounded_devi

        ctx = build_energy_context(query)
        loss = ctx.get("loss_analysis") or {}
        devi_text = build_grounded_devi(
            time_ctx=ctx.get("time_context"),
            department=ctx.get("department"),
            loss=loss,
            data_grounded=bool(ctx.get("data_grounded", True)),
        )
        answer = (
            "**Synthese poetique — jumeau numerique (donnees horaires reelles)**\n"
            f"{devi_text}\n\n"
            "**Smart Campus Energy** · Campus Energy Advisor\n"
            "Achraf ER-RAHOUTI · UMI Meknes / UM6P Benguerir · 2025-2026\n\n"
            f"{context_text[:2800]}\n\n"
            "Les graphiques de consommation, pertes et economies sont affiches sous cette reponse. "
            "Configurez la cle LLM pour une synthese poetique personnalisee."
        )
        return answer, plan

    snippet = context_text[:3500] if context_text else "Aucun contexte indexe."
    answer = (
        f"Analyse preliminaire ({task_type})\n\n"
        f"Question : {query}\n\n"
        f"{snippet}\n\n"
        "Configurez NVIDIA_API_KEY pour activer la synthese multi-agent complete."
    )
    return answer, plan
