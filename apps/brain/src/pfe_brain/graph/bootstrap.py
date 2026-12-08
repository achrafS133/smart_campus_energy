"""Bootstrap the PFE project knowledge graph with curated ontology."""

from __future__ import annotations

from pfe_brain.graph.schema import EntityType, GraphEntity, GraphRelation
from pfe_brain.graph.store import ProjectGraph


def _e(id: str, name: str, etype: EntityType, desc: str, **props) -> GraphEntity:
    return GraphEntity(id=id, name=name, entity_type=etype, description=desc, properties=props)


def _r(subj: str, pred: str, obj: str, w: float = 1.0) -> GraphRelation:
    return GraphRelation(subject_id=subj, predicate=pred, object_id=obj, weight=w)


PFE_ONTOLOGY: list[GraphEntity] = [
    _e("project:pfe", "Smart Campus Energy", EntityType.PROJECT,
       "PFE UMI/UM6P — prédiction et optimisation énergétique campus UM6P Benguerir."),
    _e("person:author", "Achraf ER-RAHOUTI", EntityType.PERSON, "Auteur du PFE, Master Data Science UMI/UM6P."),
    _e("stack:smart-eng", "Smart-Eng", EntityType.STACK,
       "Pipeline Cloud/Batch/MLOps : Medallion, XGBoost, MLflow, GCP Cloud Run."),
    _e("stack:iot", "smart-campus-iot", EntityType.STACK,
       "Pipeline Edge/Stream : MQTT, Kafka, Spark, Delta, ONNX anomalies, HorizonX."),
    _e("pipeline:data", "Pipeline Data Engineering", EntityType.PIPELINE,
       "Ingestion MQTT/Kafka, PySpark, Medallion Bronze→Silver→Gold."),
    _e("pipeline:ai", "Pipeline AI Engineering", EntityType.PIPELINE,
       "Feature engineering 24 vars, 10 modèles ML, MLflow, FastAPI serving."),
    _e("pipeline:analytics", "Pipeline Analytics & IoT", EntityType.PIPELINE,
       "Grafana, Prometheus, HorizonX, Power BI, alerting temps réel."),
    _e("dataset:twin", "Jumeau numérique UM6P", EntityType.DATASET,
       "22 salles, 3 bâtiments, profils ASHRAE cyclés 2024-2025, météo Benguerir réelle."),
    _e("dataset:ashrae", "ASHRAE Great Energy Predictor", EntityType.DATASET,
       "Jeu Kaggle — consommation électrique bâtiments, base entraînement Gold layer."),
    _e("model:xgboost", "XGBoost", EntityType.MODEL,
       "Modèle production MLflow, ~8% WAPE, 424k échantillons, 50 bâtiments."),
    _e("model:persistence", "Persistence (lag 1h)", EntityType.MODEL,
       "Baseline MAPE 7,5% — meilleur en CV compacte, référence autocorrélation."),
    _e("model:rf", "Random Forest", EntityType.MODEL, "MAPE 7,8%, meilleur compromis RMSE en CV."),
    _e("model:lgbm", "LightGBM", EntityType.MODEL, "MAPE 10,3%, alternative boosting rapide."),
    _e("tech:kafka", "Apache Kafka", EntityType.TECH, "Bus événementiel ingestion IoT et streaming."),
    _e("tech:mqtt", "MQTT / EMQX", EntityType.TECH, "Protocole IoT campus, simulateur edge gateway."),
    _e("tech:spark", "PySpark", EntityType.TECH, "Batch et streaming, agrégation Medallion."),
    _e("tech:delta", "Delta Lake", EntityType.TECH, "Stockage lakehouse versionné."),
    _e("tech:mlflow", "MLflow", EntityType.TECH, "Tracking, registry, modèle ashrae-xgboost-elec en Production."),
    _e("tech:fastapi", "FastAPI", EntityType.TECH, "API prédiction /predict, Cloud Run GCP."),
    _e("tech:grafana", "Grafana", EntityType.TECH, "Dashboards opérationnels, métriques API."),
    _e("tech:horizonx", "HorizonX", EntityType.TECH, "Dashboard temps réel campus, SSE MQTT live."),
    _e("layer:bronze", "Medallion Bronze", EntityType.TECH, "Données brutes ingérées."),
    _e("layer:silver", "Medallion Silver", EntityType.TECH, "Nettoyage, enrichissement, typage."),
    _e("layer:gold", "Medallion Gold", EntityType.TECH, "24 features horaires, agrégation ML."),
    _e("metric:mape", "MAPE", EntityType.METRIC, "Objectif < 10%, atteint (Persistence 7,5%, XGBoost prod ~8%)."),
    _e("deliv:rapport", "Rapport PDF", EntityType.DELIVERABLE, "rapport_avancement.pdf — rapport d'avancement."),
    _e("deliv:charts", "Graphiques ML", EntityType.DELIVERABLE, "17+ figures : comparaison modèles, campus load, features."),
]

PFE_RELATIONS: list[GraphRelation] = [
    _r("person:author", "AUTHORED", "project:pfe"),
    _r("stack:smart-eng", "PART_OF", "project:pfe"),
    _r("stack:iot", "PART_OF", "project:pfe"),
    _r("pipeline:data", "PART_OF", "stack:smart-eng"),
    _r("pipeline:ai", "PART_OF", "stack:smart-eng"),
    _r("pipeline:analytics", "PART_OF", "stack:smart-eng"),
    _r("pipeline:analytics", "PART_OF", "stack:iot"),
    _r("pipeline:data", "INGESTS", "dataset:ashrae"),
    _r("pipeline:data", "INGESTS", "dataset:twin"),
    _r("dataset:twin", "DERIVED_FROM", "dataset:ashrae"),
    _r("layer:bronze", "FLOWS_TO", "layer:silver"),
    _r("layer:silver", "FLOWS_TO", "layer:gold"),
    _r("pipeline:data", "PRODUCES", "layer:gold"),
    _r("layer:gold", "TRAINS", "model:xgboost"),
    _r("layer:gold", "TRAINS", "model:persistence"),
    _r("layer:gold", "TRAINS", "model:rf"),
    _r("layer:gold", "TRAINS", "model:lgbm"),
    _r("model:persistence", "COMPARES_WITH", "model:xgboost"),
    _r("model:xgboost", "OUTPERFORMS_ON", "model:persistence", 0.8),
    _r("model:xgboost", "DEPLOYED_VIA", "tech:mlflow"),
    _r("tech:mlflow", "SERVES", "tech:fastapi"),
    _r("pipeline:ai", "USES", "tech:mlflow"),
    _r("pipeline:ai", "USES", "tech:fastapi"),
    _r("pipeline:data", "USES", "tech:kafka"),
    _r("pipeline:data", "USES", "tech:spark"),
    _r("pipeline:data", "USES", "tech:delta"),
    _r("stack:iot", "USES", "tech:mqtt"),
    _r("stack:iot", "USES", "tech:kafka"),
    _r("pipeline:analytics", "USES", "tech:grafana"),
    _r("pipeline:analytics", "USES", "tech:horizonx"),
    _r("project:pfe", "TARGETS", "metric:mape"),
    _r("project:pfe", "PRODUCES", "deliv:rapport"),
    _r("project:pfe", "PRODUCES", "deliv:charts"),
    _r("model:xgboost", "EVALUATED_BY", "metric:mape"),
]


def bootstrap_project_graph() -> ProjectGraph:
    graph = ProjectGraph()
    for entity in PFE_ONTOLOGY:
        graph.add_entity(entity)
    for relation in PFE_RELATIONS:
        graph.add_relation(relation)
    return graph
