# Figures pipeline CAMPUS Ω — Draw.io (diagrams.net)

> **Projet :** PFE Achraf ER-RAHOUTI · UM6P Benguerir · CAMPUS Ω  
> **Format :** fichiers `.drawio` (XML mxGraph) · libellés français · palette UM6P  
> **Équivalent Eraser :** [`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md) · [workspace Eraser live](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy)

Les six diagrammes ci-dessous reprennent la même sémantique que les fichiers `.eraser` : groupes/swimlanes, badges de statut honnêtes (Opérationnel / Optionnel / Scaffold / Roadmap / Non impl.), couleurs UM6P (`#005293`, `#006E46`).

---

## Inventaire des fichiers

| # | Fichier Draw.io | Équivalent Eraser |
|---|-----------------|-------------------|
| 0 | [`drawio/campus_omega_architecture_global.drawio`](./drawio/campus_omega_architecture_global.drawio) | [`campus_omega_architecture.eraser`](./campus_omega_architecture.eraser) |
| 1 | [`drawio/campus_omega_phase1_local.drawio`](./drawio/campus_omega_phase1_local.drawio) | [`campus_omega_phase1_local_prototype.eraser`](./campus_omega_phase1_local_prototype.eraser) |
| 2 | [`drawio/campus_omega_phase2_gcp.drawio`](./drawio/campus_omega_phase2_gcp.drawio) | [`campus_omega_phase2_gcp_cloud.eraser`](./campus_omega_phase2_gcp_cloud.eraser) |
| 3 | [`drawio/campus_omega_etl_local_medallion.drawio`](./drawio/campus_omega_etl_local_medallion.drawio) | [`campus_omega_etl_local_medallion.eraser`](./campus_omega_etl_local_medallion.eraser) |
| 4 | [`drawio/campus_omega_etl_gcp_medallion.drawio`](./drawio/campus_omega_etl_gcp_medallion.drawio) | [`campus_omega_etl_gcp_medallion.eraser`](./campus_omega_etl_gcp_medallion.eraser) |
| 5 | [`drawio/campus_omega_data_sources_org.drawio`](./drawio/campus_omega_data_sources_org.drawio) | [`campus_omega_data_sources_org.eraser`](./campus_omega_data_sources_org.eraser) |

**Regénérer** (après édition du script) :

```powershell
python docs/architecture/drawio/generate_campus_omega_drawio.py
```

---

## Ouvrir et éditer dans Draw.io

### Méthode A — diagrams.net (navigateur, recommandée)

1. Ouvrir [https://app.diagrams.net](https://app.diagrams.net) (gratuit, sans compte obligatoire).
2. **File → Open from → Device** (ou glisser-déposer le fichier `.drawio`).
3. Naviguer vers `docs/architecture/drawio/<nom>.drawio` dans le monorepo.
4. Éditer visuellement comme sur Eraser : déplacer blocs, recâbler flèches, ajuster couleurs.
5. **File → Export as → PNG** (ou SVG) pour le mémoire LaTeX — résolution ≥ 2400 px de large.

### Méthode B — VS Code / Cursor (extension Draw.io)

1. Installer l’extension **Draw.io Integration** (`hediet.vscode-drawio`).
2. Ouvrir directement `docs/architecture/drawio/campus_omega_phase1_local.drawio` dans l’éditeur.
3. Sauvegarder (`Ctrl+S`) — le XML est mis à jour sur disque.
4. Clic droit → **Export to PNG** (selon extension) ou export via diagrams.net.

### Méthode C — Desktop Draw.io

1. Télécharger [draw.io Desktop](https://github.com/jgraph/drawio-desktop/releases) si travail hors-ligne jury.
2. **File → Open** → sélectionner le `.drawio` du repo.

---

## Légende badges (identique Eraser / AGENTS.md)

| Badge | Couleur | Signification |
|-------|---------|---------------|
| **Opérationnel** | Vert `#006E46` | Démo jury, stack Docker locale |
| **Optionnel** | Ambre `#F59E0B` | Nécessite clés GCP / NVIDIA ou deploy manuel |
| **Scaffold** | Gris `#64748B` | Module présent, pas branché prod jury |
| **Roadmap** | Gris clair `#94A3B8` (bordure pointillée) | Spark/Delta continu, pas prod jury |
| **Non impl.** | Rouge `#EF4444` | Hors scope PFE (ex. Notion RAG) |

Formes utilisées : rectangles arrondis (services), cylindres (MinIO, PostgreSQL), nuages (Kafka, GCS, Cloud Run).

---

## Captions LaTeX (mémoire)

Les captions sont **identiques** à [`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md) — remplacer uniquement le nom de fichier PNG exporté.

Exemple Phase 1 :

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{drawio-phase1-local.png}
\caption{Architecture du prototype local — Phase 1 (CAMPUS Ω) : sources jumeau
(ASHRAE, Open-Meteo, MQTT replay) $\rightarrow$ ETL local (Kafka, Spark,
\kw{workflow.py}, MinIO) $\rightarrow$ Gold Parquet $\rightarrow$ MLflow/FastAPI
$\rightarrow$ Grafana, Power BI, Command Center.}
\label{fig:drawio-phase1-local}
\end{figure}
```

Placer les PNG dans `latex_report/assets/figures/` ou `assets/figures/` selon `\graphicspath`.

---

## Comparaison Eraser ↔ Draw.io

| Aspect | Eraser | Draw.io |
|--------|--------|---------|
| Format source | DSL texte `.eraser` | XML `.drawio` |
| Édition visuelle | Oui (workspace cloud) | Oui (diagrams.net, VS Code) |
| Icônes marque | Kafka, MLflow, GCP natives | Formes + libellés texte |
| Badges statut | Couleur nœud | Bordure + libellé ● Statut |
| Git / diff | DSL compact | XML verbeux ; regénérer via script si besoin |
| Export mémoire | PNG/SVG Eraser | PNG/SVG diagrams.net |

Les deux jeux de figures restent synchronisés conceptuellement ; privilégier **Eraser** pour le lien workspace jury live, **Draw.io** pour édition offline ou intégration VS Code.

---

## Documents liés

- Eraser (captions détaillées) : [`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md)
- Blueprint exécutif Eraser : [`campus_omega_architecture.eraser`](./campus_omega_architecture.eraser)
- Hybride local ↔ GCP : [`../architecture-gcp.md`](../architecture-gcp.md)
- README architecture : [`README.md`](./README.md)
