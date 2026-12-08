from pfe_brain.knowledge.chunker import chunk_text
from pfe_brain.knowledge.store import KnowledgeStore


def test_chunk_text_splits_long_content():
    text = "A" * 2000
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    assert len(chunks) >= 3
    assert all(len(c) <= 600 for c in chunks)


def test_knowledge_store_search():
    store = KnowledgeStore()
    store.upsert("doc://test", "Test", "Smart Campus Energy XGBoost", [1.0, 0.0, 0.0])
    store.upsert("doc://test2", "Other", "Unrelated topic", [0.0, 1.0, 0.0])
    hits = store.search([1.0, 0.0, 0.0], top_k=1)
    assert hits[0][0].title == "Test"
