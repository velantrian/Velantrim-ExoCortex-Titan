"""Regression coverage for stale per-instance L0 entries after durable erasure.

All records and SQLite stores are synthetic and pytest-temporary.
"""
from __future__ import annotations

import sqlite3

from core.embedding_store import EmbeddingStore
from core.erasure_coordinator import COMPLETE, ErasureCoordinator
from core.memory import SQLiteGraphStore
from core.ngram_index import NGramIndex


def _rig(tmp_path):
    facts_path = str(tmp_path / "facts.db")
    store_a = SQLiteGraphStore(facts_path)
    store_b = SQLiteGraphStore(facts_path)
    embeddings = EmbeddingStore(str(tmp_path / "embeddings.db"))
    embeddings.ensure_table()
    ngram = NGramIndex(str(tmp_path / "ngram.db"))
    coordinator = ErasureCoordinator(
        store=store_a, embedding_store=embeddings, ngram_index=ngram
    )
    return facts_path, store_a, store_b, embeddings, ngram, coordinator


def _close_if_supported(obj) -> None:
    close = getattr(obj, "close", None)
    if close:
        close()


def _store(store, fact_id: str, claim: str) -> None:
    assert store.store_fact({
        "fact_id": fact_id,
        "claim": claim,
        "source": "synthetic_l0_erasure_regression",
        "confidence": 0.9,
    }) is True


def test_durable_erasure_is_visible_to_warmed_second_store_point_lookup(tmp_path):
    facts_path, store_a, store_b, embeddings, ngram, coordinator = _rig(tmp_path)
    target = "synthetic-point-erasure-target"
    control = "synthetic-point-erasure-control"
    try:
        _store(store_a, target, "synthetic point target to erase")
        _store(store_a, control, "synthetic point control remains")
        assert store_b.get_fact(target) is not None
        assert store_b.get_fact(control) is not None

        report = coordinator.erase_fact_durable(
            target,
            reason="synthetic-regression",
            actor="synthetic-test",
        )

        assert report["outcome"] == COMPLETE
        with sqlite3.connect(facts_path) as conn:
            assert conn.execute(
                "SELECT 1 FROM facts WHERE fact_id = ?", (target,)
            ).fetchone() is None
        assert store_b.get_fact(target) is None
        assert store_b.get_fact(control)["claim"] == "synthetic point control remains"
    finally:
        for obj in (store_a, store_b, embeddings, ngram):
            _close_if_supported(obj)


def test_durable_erasure_is_visible_to_warmed_second_store_batch_lookup(tmp_path):
    facts_path, store_a, store_b, embeddings, ngram, coordinator = _rig(tmp_path)
    target = "synthetic-batch-erasure-target"
    control = "synthetic-batch-erasure-control"
    try:
        _store(store_a, target, "synthetic batch target to erase")
        _store(store_a, control, "synthetic batch control remains")
        assert store_b.get_facts_by_ids([target, control])

        report = coordinator.erase_fact_durable(
            target,
            reason="synthetic-regression",
            actor="synthetic-test",
        )

        assert report["outcome"] == COMPLETE
        with sqlite3.connect(facts_path) as conn:
            assert conn.execute(
                "SELECT 1 FROM facts WHERE fact_id = ?", (target,)
            ).fetchone() is None
        assert store_b.get_facts_by_ids([target]) == []
        remaining = store_b.get_facts_by_ids([control])
        assert [fact["claim"] for fact in remaining] == [
            "synthetic batch control remains"
        ]
    finally:
        for obj in (store_a, store_b, embeddings, ngram):
            _close_if_supported(obj)
