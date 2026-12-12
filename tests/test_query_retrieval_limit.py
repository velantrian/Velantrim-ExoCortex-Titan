"""Regression for forwarding the /query retrieval budget through the pipeline."""
import importlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize("route", ["normal", "cross-domain", "cross-domain-fallback"])
def test_pipeline_keeps_retrieval_limit(monkeypatch, route):
    # Some server tests reload core modules; bind to the current instances.
    pipeline = importlib.import_module("core.pipeline")
    cross_domain = importlib.import_module("core.cross_domain")
    search = Mock(return_value=[])
    plan = object()
    cross_search = Mock(return_value=([], plan))
    if route == "cross-domain-fallback":
        cross_search.side_effect = RuntimeError("cross-domain retrieval unavailable")

    monkeypatch.setattr(pipeline, "retrieve", search)
    monkeypatch.setattr(cross_domain, "is_cross_domain_enabled", lambda: route != "normal")
    monkeypatch.setattr(cross_domain, "plan_query", lambda *_: plan)
    monkeypatch.setattr(
        cross_domain, "get_cross_domain_layer", lambda: SimpleNamespace(retrieve=cross_search)
    )

    pipeline.run("Select a document edition", domain="science", top_k=6)

    if route == "normal":
        cross_search.assert_not_called()
    else:
        cross_search.assert_called_once_with(
            "Select a document edition", k=6, domain="science", plan=plan
        )
    if route == "cross-domain":
        search.assert_not_called()
    else:
        search.assert_called_once_with("Select a document edition", k=6, domain="science")
