from pfe_brain.graph.bootstrap import bootstrap_project_graph
from pfe_brain.graph.store import ProjectGraph


def test_bootstrap_graph():
    g = bootstrap_project_graph()
    assert g.stats["entities"] >= 20
    assert g.stats["relations"] >= 15


def test_mermaid_catalog():
    from pfe_brain.graph.mermaid import DIAGRAM_CATALOG, get_diagram

    assert len(DIAGRAM_CATALOG) >= 4
    title, code = get_diagram("architecture")
    assert "flowchart" in code
    assert "Smart-Eng" in code or "CLOUD" in code


def test_energy_flow_diagram_catalog():
    from pfe_brain.graph.mermaid import DIAGRAM_CATALOG, ENERGY_FLOW_DIAGRAM, get_diagram

    assert "energy-flow" in DIAGRAM_CATALOG
    title, code = get_diagram("energy-flow")
    assert title
    assert code == ENERGY_FLOW_DIAGRAM
    assert "flowchart" in code
    assert "DEVI" in code


def test_graph_expand():
    from pfe_brain.graph.mermaid import render_subgraph

    g = bootstrap_project_graph()
    sub = g.expand_from_query("XGBoost MLflow", hops=2)
    names = {n.name for n in sub.nodes}
    assert "XGBoost" in names or "MLflow" in names
    mmd = render_subgraph(sub.nodes, sub.edges)
    assert "flowchart" in mmd
    assert "subgraph" in mmd
