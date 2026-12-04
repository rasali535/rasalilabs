"""Contract and resilience tests for the Ralion OS Mari adapter."""
import json

import httpx
import pytest

from backend.mari_client import MariConfig, MariIntelligenceClient, API_PATH, FALLBACK_MESSAGE


def config(**overrides):
    values = {
        "base_url": "https://ralion.example",
        "api_key": "mari_live_test_only",
        "timeout_seconds": 3.0,
        "max_connect_retries": 1,
        "failure_threshold": 2,
        "circuit_cooldown_seconds": 30.0,
    }
    values.update(overrides)
    return MariConfig(**values)


@pytest.mark.asyncio
async def test_posts_to_versioned_mari_endpoint_with_bearer_and_correlation_id():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["authorization"] = request.headers.get("authorization")
        seen["request_id"] = request.headers.get("x-request-id")
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={
            "success": True,
            "requestId": "upstream-123",
            "answer": "Mari response",
            "model": "mari-model",
            "modelSucceeded": True,
            "fallbackUsed": False,
            "usage": {"totalTokens": 42},
        })

    client = MariIntelligenceClient(config(), transport=httpx.MockTransport(handler))
    result = await client.query("Prepare a company growth plan", "company-request-1")

    assert result.status == "ok"
    assert result.fallback_used is False
    assert result.answer == "Mari response"
    assert seen["url"] == f"https://ralion.example{API_PATH}"
    assert seen["authorization"] == "Bearer mari_live_test_only"
    assert seen["request_id"] == "company-request-1"
    assert seen["body"] == {"query": "Prepare a company growth plan", "responseFormat": "text"}


@pytest.mark.asyncio
async def test_unconfigured_client_returns_explicit_degraded_fallback():
    client = MariIntelligenceClient(config(base_url="", api_key=""))
    result = await client.query("Hello")
    assert result.status == "degraded"
    assert result.fallback_used is True
    assert result.error_code == "MARI_NOT_CONFIGURED"
    assert "not executed or completed" in result.answer


@pytest.mark.asyncio
async def test_upstream_fallback_is_not_reported_as_success():
    def handler(_request):
        return httpx.Response(200, json={
            "success": True, "answer": "deterministic fallback",
            "modelSucceeded": False, "fallbackUsed": True,
        })

    client = MariIntelligenceClient(config(), transport=httpx.MockTransport(handler))
    result = await client.query("Summarise the plan")
    assert result.status == "degraded"
    assert result.fallback_used is True
    assert result.error_code == "MARI_MODEL_FALLBACK"
    assert result.answer == FALLBACK_MESSAGE


@pytest.mark.asyncio
async def test_http_error_fails_closed_without_leaking_upstream_body():
    def handler(_request):
        return httpx.Response(401, text="secret details must not leak")

    client = MariIntelligenceClient(config(), transport=httpx.MockTransport(handler))
    result = await client.query("Hello")
    assert result.status == "degraded"
    assert result.error_code == "MARI_UPSTREAM_HTTP_401"
    assert "secret details" not in result.answer


@pytest.mark.asyncio
async def test_circuit_opens_after_threshold_and_blocks_further_requests():
    calls = {"count": 0}

    def handler(_request):
        calls["count"] += 1
        return httpx.Response(503)

    client = MariIntelligenceClient(config(), transport=httpx.MockTransport(handler))
    await client.query("first")
    await client.query("second")
    third = await client.query("third")

    assert calls["count"] == 2
    assert third.error_code == "MARI_CIRCUIT_OPEN"
    assert client.diagnostics()["circuit"] == "open"


@pytest.mark.asyncio
async def test_connect_error_is_retried_once_but_read_timeout_is_not():
    calls = {"connect": 0, "timeout": 0}

    def connect_handler(_request):
        calls["connect"] += 1
        raise httpx.ConnectError("offline")

    connect_client = MariIntelligenceClient(config(), transport=httpx.MockTransport(connect_handler))
    connect_result = await connect_client.query("connect")
    assert calls["connect"] == 2
    assert connect_result.error_code == "MARI_CONNECT_ERROR"

    def timeout_handler(_request):
        calls["timeout"] += 1
        raise httpx.ReadTimeout("ambiguous response")

    timeout_client = MariIntelligenceClient(config(), transport=httpx.MockTransport(timeout_handler))
    timeout_result = await timeout_client.query("timeout")
    assert calls["timeout"] == 1
    assert timeout_result.error_code == "MARI_REQUEST_FAILED"


def test_diagnostics_never_expose_api_key():
    client = MariIntelligenceClient(config(api_key="mari_live_do_not_expose"))
    status = client.diagnostics()
    assert status["configured"] is True
    assert status["credentialConfigured"] is True
    assert "apiKey" not in status
    assert "mari_live_do_not_expose" not in str(status)


def test_configuration_rejects_non_tls_remote_endpoint():
    client = MariIntelligenceClient(config(base_url="http://ralion.example"))
    assert client.diagnostics()["configured"] is False
