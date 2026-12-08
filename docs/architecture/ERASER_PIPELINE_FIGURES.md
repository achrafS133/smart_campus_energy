# Figures pipeline — Eraser (source autoritative)

> **Projet :** PFE Achraf ER-RAHOUTI · UM6P Benguerir  
> **Format :** fichiers `.eraser` (DSL Eraser.io) · libellés français · palette UM6P `#005293` / `#006E46`  
> **Style :** **mode clair (white)** · `colorMode light` · `styleMode plain` · export PNG `theme: light` · `background: true`  
> **Draw.io :** **déprécié** — voir [`DRAWIO_PIPELINE_FIGURES.md`](./DRAWIO_PIPELINE_FIGURES.md) (archive)

**Eraser est la source autoritative** pour tous les diagrammes pipeline. Les fichiers `.eraser` dans `docs/architecture/` sont versionnés Git ; le workspace live sert à l'édition visuelle et à l'export PNG mémoire.

**Workspace live :** [Smart Campus Energy](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy)

---

## Inventaire complet (13 diagrammes · mode clair + icônes)

| # | Diagramme | Fichier `.eraser` | Diagram ID Eraser | PNG mémoire LaTeX | Chapitre |
|---|-----------|-------------------|-------------------|-------------------|----------|
| 1 | Architecture globale exécutive (6 blocs) | [`campus_omega_architecture_global.eraser`](./campus_omega_architecture_global.eraser) | [`u-_Jh0qRPxaglNVbaCMv`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=u-_Jh0qRPxaglNVbaCMv) | `figures/schemas/12_architecture_globale.png` | ch.3 §3.1 |
| 2 | Mapping hybride local ↔ GCP | [`campus_omega_hybrid_cloud.eraser`](./campus_omega_hybrid_cloud.eraser) | [`1w2KXjHYLaT8vT8hpyUV`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=1w2KXjHYLaT8vT8hpyUV) | `figures/schemas/11_cloud_hybride.png` | ch.3 §3.1 |
| 3 | Architecture Medallion (conceptuelle B→S→G) | [`campus_omega_medallion_pipeline.eraser`](./campus_omega_medallion_pipeline.eraser) | [`DR62Nq65E8A52TASTLwU`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=DR62Nq65E8A52TASTLwU) | `figures/medallion_architecture.png` | ch.2 §2.2 |
| 4 | ETL local · Medallion | [`campus_omega_etl_local_medallion.eraser`](./campus_omega_etl_local_medallion.eraser) | [`K5S2F5tcqTwjTFGrSvO0`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=K5S2F5tcqTwjTFGrSvO0) | `figures/pipelines/diagrams/etl-local-medallion.png` | ch.3 §3.3 |
| 5 | ETL GCP · Medallion GCS | [`campus_omega_etl_gcp_medallion.eraser`](./campus_omega_etl_gcp_medallion.eraser) | [`6_sWdCfh050BVwiSZAEM`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6_sWdCfh050BVwiSZAEM) | `figures/pipelines/diagrams/etl-gcp-medallion.png` | référence |
| 6 | Phase 1 · Prototype local | [`campus_omega_phase1_local_prototype.eraser`](./campus_omega_phase1_local_prototype.eraser) | [`gE18b_-TfdnA0B5lVHFh`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=gE18b_-TfdnA0B5lVHFh) | `figures/pipelines/diagrams/phase1-prototype-local.png` | référence |
| 7 | Phase 2 · GCP Cloud | [`campus_omega_phase2_gcp_cloud.eraser`](./campus_omega_phase2_gcp_cloud.eraser) | [`Ng9omk2xLLH9dTPGOW6_`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=Ng9omk2xLLH9dTPGOW6_) | `figures/pipelines/diagrams/phase2-gcp-cloud.png` | référence |
| 8 | Organisation sources `data/` | [`campus_omega_data_sources_org.eraser`](./campus_omega_data_sources_org.eraser) | [`igC9M7-_EsVOVYDWyyz7`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=igC9M7-_EsVOVYDWyyz7) | `figures/pipelines/diagrams/sources-data-organisation.png` | référence |
| 9 | Architecture globale détaillée | [`campus_omega_architecture.eraser`](./campus_omega_architecture.eraser) | [`6jqnYo8U05x3Lin1VyXJ`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6jqnYo8U05x3Lin1VyXJ) | — (référence interne) | — |
| 10 | Pipeline RAG hybride | [`campus_omega_rag_pipeline_v2.eraser`](./campus_omega_rag_pipeline_v2.eraser) | [`irmIIXCRAcpKdD4RMlDC`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=irmIIXCRAcpKdD4RMlDC) | `figures/schemas/22_rag_pipeline.png` | ch.2 §2.5.1 · ch.3 §3.7.2 |
| 11 | LangGraph multi-agents | [`campus_omega_langgraph_agents.eraser`](./campus_omega_langgraph_agents.eraser) | [`3fFxG7YFsGpT4Is2sC1S`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=3fFxG7YFsGpT4Is2sC1S) | `figures/schemas/21_agent_brain.png` | ch.2 §2.5.2 · ch.3 §3.7.1 |
| 12 | Workflow MLOps (train → MLflow → serve → PSI) | [`campus_omega_mlops_workflow.eraser`](./campus_omega_mlops_workflow.eraser) | [`uCFwWiUUvJZtzr5JIiCJ`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=uCFwWiUUvJZtzr5JIiCJ) | `figures/pipelines/diagrams/mlops-workflow.png` | référence ch.3 |
| 13 | Ingestion IoT MQTT → Kafka | [`campus_omega_iot_kafka_ingestion.eraser`](./campus_omega_iot_kafka_ingestion.eraser) | [`uAKhdP2H4vle-1PIXkp1`](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=uAKhdP2H4vle-1PIXkp1) | `figures/pipelines/diagrams/iot-kafka-ingestion.png` | référence ch.2/3 |

**Copies miroir :** `latex_report/figures/ch2_ch3/` (6 figures principales du mémoire).

---

## Style mode clair (white mode)

| Paramètre DSL | Valeur |
|---------------|--------|
| `colorMode` | `light` |
| `styleMode` | `plain` |
| `typeface` | `clean` |
| Export MCP | `theme: light`, `background: true`, `imageQuality: 3` |
| Accents UM6P | marine `#005293`, vert `#006E46`, ambre MLOps `#F59E0B` |
| Fond | **blanc** (pas de thème sombre) |

---

## Export PNG pour le mémoire LaTeX

### Méthode A — Eraser app

1. Ouvrir le [workspace](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy).
2. Sélectionner le diagramme (liens ci-dessus).
3. **Export → PNG**, fond blanc, zoom ≥ 200 %.
4. Enregistrer au chemin PNG cible.

### Méthode B — MCP Eraser (`export_diagram`)

```text
fileId=KWd9PEletebTEMMqUfzy
diagramId=<id>
format=png
theme=light
background=true
imageQuality=3
```

### Méthode C — Import DSL local

1. Éditer le `.eraser` dans `docs/architecture/`.
2. Importer sur eraser.io (Import / coller).
3. Exporter PNG comme en méthode A.

---

## Conventions DSL

| Élément | Convention |
|---------|------------|
| **Couleurs UM6P** | Bleu `#005293` · Vert `#006E46` · Ambre `#F59E0B` MLOps |
| **Statuts** | Opérationnel · Optionnel · Scaffold · Roadmap · Non impl. |
| **Connexions** | `>` temps réel · `-->` batch/CI · `<-->` interactif · `-.->` miroir/roadmap |
| **Icônes Eraser** | `kafka`, `mqtt`, `minio`, `mlflow`, `fastapi`, `grafana`, `prometheus`, `power-bi`, `react`, `docker`, `python`, `spark`, `gitlab`, `ollama`, `qdrant`, `notion`, `langgraph`, `brain`, `nvidia`, `gcp-*`, `scikit-learn`, `postgres`, `redis` |
| **Titres visibles** | Français neutre — **pas de « CAMPUS Ω »** dans les labels exportés |
| **Honnêteté** | Qdrant=scaffold · Notion RAG=non impl. · Nemotron=optionnel · Delta=roadmap |

---

## Figures non-Eraser (LaTeX ch.2/ch.3)

| Figure | Source | Statut |
|--------|--------|--------|
| `Architecture Lambda.png` | externe / legacy | conservée telle quelle |
| `Architecture kappa.png` | externe / legacy | conservée telle quelle |
| `IA_hierarchie.png` | assets repo | screenshot / asset |
| Captures (MLflow, Grafana, Kafka UI, …) | `figures/pipelines/screenshots/` | captures démonstration |

---

## Vérification cohérence code

| Assertion diagramme | Source de vérité repo |
|--------------------|------------------------|
| Gold 13 993 lignes · 23 features | `um6p_gold_manifest.json` · `feature_contract.py` |
| `operational_start=2024-05-15` | `um6p_preprocessing.py` |
| 3 pôles GU / Science / Engineering | `apps/iot-edge/data/DATA_LOGIC.md` |
| Cloud Run `europe-west1` | `docs/architecture-gcp.md` |
| Pas SharePoint | Power BI Desktop + CSV exports uniquement |

---

## Documents liés

- Hybride local ↔ GCP : [`../architecture-gcp.md`](../architecture-gcp.md)
- PNG mémoire : [`../../latex_report/figures/pipelines/README.md`](../../latex_report/figures/pipelines/README.md)
- Draw.io (archive) : [`DRAWIO_PIPELINE_FIGURES.md`](./DRAWIO_PIPELINE_FIGURES.md)
