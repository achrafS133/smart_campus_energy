from __future__ import annotations

import re

TASK_PATTERNS: list[tuple[str, str, list[str]]] = [
    (
        "action",
        r"retrain|ré[- ]?entraîner|re[- ]?entrainer|slack|alerte|alert|webhook|"
        r"system\s+health|santé\s+du\s+système|sante\s+du\s+systeme|pipeline\s+health|"
        r"trigger\s+retrain|lance[rz]?\s+(le\s+)?retrain|état\s+du\s+système|etat\s+du\s+systeme|"
        r"check\s+(the\s+)?system|envoie[rz]?\s+(un\s+)?(message|alerte)",
        [
            "Detect action intent (retrain / Slack / health)",
            "Execute matching tool(s)",
            "Summarize result for the operator",
        ],
    ),
    (
        "energy_creative",
        r"énergie|energie|consommation|kwh|kw\b|perte|pertes|perdre|gaspill|économ|econom|mad|budget|"
        r"département|departement|batiment|bâtiment|local|gu\b|engineering|science|heure|matin|soir|nuit|"
        r"température|temperature|humidité|humidite|devi|poème|poem|créatif|creatif|optimis|graphique|"
        r"analyse.*campus|campus.*analyse|facture|co[uû]t",
        [
            "Parser heure / département / météo depuis la question",
            "Calculer consommation, pertes et coûts MAD",
            "Composer devi + analyse détaillée + graphiques + recommandations",
        ],
    ),
    (
        "architecture",
        r"architecture|pipeline|stack|medallion|kafka|mqtt|graphe|schema|flux|infra",
        ["Cartographier les stacks Smart-Eng et IoT", "Traverser le graphe PART_OF/USES", "Synthétiser le flux bout-en-bout"],
    ),
    (
        "ml_analysis",
        r"modèle|model|mape|xgboost|persistence|ml|métrique|comparaison|feature",
        ["Récupérer métriques ML", "Comparer les 10 algorithmes", "Justifier le choix production"],
    ),
    (
        "description",
        r"décris|decris|explique|présente|presente|qu'est|objectif|projet|pfe|jumeau",
        ["Décrire le contexte PFE", "Enrichir via graphe de connaissances", "Structurer pour jury/soutenance"],
    ),
    (
        "graph_explore",
        r"relation|noeud|nœud|connect|lien|depend|dépend",
        ["Explorer le sous-graphe", "Lister entités et relations", "Produire vue Mermaid"],
    ),
]


def classify_task(query: str) -> tuple[str, list[str]]:
    q = query.lower()
    for task_type, pattern, plan in TASK_PATTERNS:
        if re.search(pattern, q, re.IGNORECASE):
            return task_type, plan
    return "description", [
        "Analyser la question",
        "Récupérer preuves documentaires + graphe",
        "Répondre de façon structurée",
    ]
