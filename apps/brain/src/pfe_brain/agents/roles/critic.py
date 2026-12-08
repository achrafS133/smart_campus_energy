from __future__ import annotations

import re

from pfe_brain.graph.schema import CriticVerdict, GraphSubgraph


def evaluate_answer(
    draft: str,
    context_text: str,
    subgraph: GraphSubgraph | None = None,
    task_type: str = "description",
) -> tuple[CriticVerdict, str]:
    if not draft.strip():
        return CriticVerdict.REJECT, "Réponse vide."

    evidence = (context_text or "").lower()
    draft_l = draft.lower()

    if "mape" in draft_l:
        for num in re.findall(r"\d+[,.]?\d*\s*%", draft):
            normalized = num.replace(" ", "")
            if normalized not in evidence and not any(
                x in evidence for x in ("7,5", "7.5", "8", "11,1", "11.1")
            ):
                return CriticVerdict.REVISE, f"Vérifier le chiffre {num} — doit provenir des métriques documentées."

    keywords = [w for w in draft_l.split() if len(w) > 5][:8]
    overlap = sum(1 for kw in keywords if kw in evidence)
    if overlap == 0 and len(keywords) > 3 and evidence:
        return CriticVerdict.REVISE, "Faible ancrage documentaire — citer les sources [1] et le graphe."

    if task_type in ("architecture", "graph_explore") and subgraph and not subgraph.nodes:
        return CriticVerdict.REVISE, "Requête architecture/graphe sans noeuds — enrichir avec le graphe projet."

    if "jumeau" in draft_l or overlap >= 2:
        return CriticVerdict.ACCEPT, "Réponse ancrée dans les preuves."

    if "je ne sais pas" in draft_l or "information manque" in draft_l:
        return CriticVerdict.ACCEPT, "Incertitude explicite acceptée."

    return CriticVerdict.ACCEPT, "Réponse validée."
