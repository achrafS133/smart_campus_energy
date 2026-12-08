"""Guided analysis Q&A pack for Campus Energy Advisor."""

from __future__ import annotations

JURY_PROMPTS: list[dict[str, str]] = [
    {
        "id": "jury-xgboost",
        "label": "Pourquoi XGBoost ?",
        "category": "ML",
        "question": "Pourquoi XGBoost a ete choisi en production plutot que Persistence ou Random Forest ?",
    },
    {
        "id": "jury-persistence",
        "label": "Baseline Persistence",
        "category": "ML",
        "question": "Expliquez le role de la baseline Persistence (MAPE 7,5 %) et ses limites pour le deploiement.",
    },
    {
        "id": "jury-digital-twin",
        "label": "Jumeau numerique",
        "category": "Donnees",
        "question": "Les donnees campus sont-elles reelles ? Precisez la methodologie du jumeau numerique ASHRAE et ses limites.",
    },
    {
        "id": "jury-ashrae",
        "label": "Source ASHRAE",
        "category": "Donnees",
        "question": "Comment les profils ASHRAE et la meteo Benguerir alimentent le jumeau numerique UM6P ?",
    },
    {
        "id": "jury-architecture",
        "label": "2 pipelines",
        "category": "Architecture",
        "question": "Comparez les pipelines Smart-Eng (cloud/batch) et smart-campus-iot (edge/stream) : complementarite et limites.",
    },
    {
        "id": "jury-medallion",
        "label": "Medallion",
        "category": "Architecture",
        "question": "Decrivez l'architecture Medallion Bronze-Silver-Gold et le role de chaque couche dans le projet.",
    },
    {
        "id": "jury-mlops",
        "label": "MLOps",
        "category": "MLOps",
        "question": "Comment MLflow, le registre de modeles et le deploiement Cloud Run assurent la tracabilite MLOps ?",
    },
    {
        "id": "jury-features",
        "label": "24 features",
        "category": "ML",
        "question": "Quelles sont les 24 features du modele Gold et pourquoi les lags 1h/24h/168h sont critiques ?",
    },
    {
        "id": "jury-iot",
        "label": "IoT edge",
        "category": "IoT",
        "question": "Quel est le role d'EMQX, Kafka et ONNX dans la detection d'anomalies edge ?",
    },
    {
        "id": "jury-latency",
        "label": "Latence",
        "category": "Architecture",
        "question": "Quelle latence d'ingestion visez-vous (MQTT/Kafka) et comment la mesurez-vous ?",
    },
    {
        "id": "jury-generalisation",
        "label": "Generalisation",
        "category": "ML",
        "question": "Comment le modele generalise sur 50 batiments et 424k echantillons en production ?",
    },
    {
        "id": "jury-livrables",
        "label": "Livrables",
        "category": "Projet",
        "question": "Quels sont les livrables du PFE (rapport, dashboards, APIs) et leur niveau de maturite ?",
    },
    {
        "id": "jury-limites",
        "label": "Limites",
        "category": "Projet",
        "question": "Quelles sont les principales limites methodologiques et les perspectives d'amelioration ?",
    },
    {
        "id": "jury-valeur",
        "label": "Valeur UM6P",
        "category": "Projet",
        "question": "Quelle valeur concrete ce systeme apporte-t-il au campus UM6P Benguerir ?",
    },
    {
        "id": "jury-comparaison",
        "label": "10 modeles",
        "category": "ML",
        "question": "Resumez la comparaison des 10 modeles ML et la methodologie de validation croisee temporelle.",
    },
]


def jury_qa_markdown() -> str:
    """Structured markdown indexed for RAG retrieval."""
    lines = [
        "# Pack Analyses Approfondies — Smart Campus Energy PFE",
        "",
        "Questions guidees sur l'objectif du projet, l'architecture, le ML et l'IoT campus.",
        "Reponses ancrees sur les documents du monorepo et les metriques ML.",
        "",
    ]
    for i, p in enumerate(JURY_PROMPTS, 1):
        lines.extend(
            [
                f"## Q{i}. [{p['category']}] {p['label']}",
                "",
                f"**Question :** {p['question']}",
                "",
                f"**Points cles a couvrir :** voir DESCRIPTION_PROJET, metriques ML, architecture.",
                "",
            ]
        )
    return "\n".join(lines)
