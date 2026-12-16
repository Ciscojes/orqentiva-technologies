"""Regresiones de privacidad del asistente y fusión de políticas."""
import logging
from datetime import date

import httpx
import pytest

from app import llm
from app.services import chat, knowledge


@pytest.fixture
def isolated_log(monkeypatch, caplog):
    # Alembic can reconfigure application loggers during migration tests.
    logger = logging.Logger("tfm.llm", level=logging.INFO)
    logger.addHandler(caplog.handler)
    monkeypatch.setattr(llm, "logger", logger)
    return caplog


def test_contact_stays_local_even_if_address_contains_policy_term(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("El contacto no debe llegar al LLM ni al RAG")

    monkeypatch.setattr(llm, "extract", unexpected)
    monkeypatch.setattr(chat, "answer", unexpected)
    monkeypatch.setattr(chat, "public_catalog", lambda *_: {"name": "Alfa", "services": [], "team": []})
    turn = chat.Turn(message="pago@example.com", draft=chat.Draft(step="contact"))
    result = chat.run_chat("alfa", turn, None, use_llm=True)
    assert result["draft"].contact == "pago@example.com"
    assert result["proposal"] is None


def test_response_values_not_logged(monkeypatch, isolated_log):
    monkeypatch.setenv("LLM_API_KEY", "simulada")
    monkeypatch.setenv("LLM_MODEL", "simulado")
    monkeypatch.setattr(llm, "request_json", lambda *_: {"name": "Persona Demo"})
    fields = llm.extract("Soy Persona Demo", {"services": [], "team": []}, date(2026, 12, 15), "es")
    assert fields["name"] == "Persona Demo"
    assert "name" in isolated_log.text
    assert "Persona Demo" not in isolated_log.text


def test_duplicate_document_titles_keep_different_paragraphs():
    one = {"title": "Condiciones", "paragraph": 1, "quote": "Se acepta tarjeta."}
    two = {**one, "quote": "Cancelaciones con aviso previo."}
    assert knowledge.fuse([(1, one)], [(1, two), (0.8, dict(one))]) == [one, two]


def test_provider_body_not_logged(monkeypatch, isolated_log):
    monkeypatch.setenv("LLM_MODEL", "simulado")
    request = httpx.Request("POST", "https://example.test/chat")
    response = httpx.Response(401, request=request, text="Private content: demo@example.com")

    def rejected(payload):
        raise httpx.HTTPStatusError("Unauthorized", request=request, response=response)

    monkeypatch.setattr(llm, "call_model", rejected)
    assert llm.request_json("test", {}) is None
    assert "401" in isolated_log.text
    assert "demo@example.com" not in isolated_log.text
