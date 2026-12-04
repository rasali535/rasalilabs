"""Authenticated client for the Ralion OS Mari Intelligence API.

The API key must belong to a dedicated internal Ralion workspace and be
restricted to intelligence:read (plus knowledge:read only when explicitly
required). Never pass this credential to a browser or an agent prompt.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

API_PATH = "/api/mari/v1/intelligence"
FALLBACK_MESSAGE = (
    "Mari Intelligence is currently unavailable. I have not executed or "
    "completed any requested work. Please retry when the Mari connection "
    "is restored."
)


@dataclass(frozen=True)
class MariConfig:
    base_url: str
    api_key: str
    timeout_seconds: float = 15.0
    max_connect_retries: int = 1
    failure_threshold: int = 3
    circuit_cooldown_seconds: float = 30.0

    @classmethod
    def from_env(cls) -> "MariConfig":
        return cls(
            base_url=os.getenv("MARI_INTELLIGENCE_BASE_URL", "").strip().rstrip("/"),
            api_key=os.getenv("MARI_INTELLIGENCE_API_KEY", "").strip(),
            timeout_seconds=_bounded_float("MARI_INTELLIGENCE_TIMEOUT_SECONDS", 15.0, 2.0, 60.0),
            max_connect_retries=_bounded_int("MARI_INTELLIGENCE_CONNECT_RETRIES", 1, 0, 1),
            failure_threshold=_bounded_int("MARI_INTELLIGENCE_CIRCUIT_FAILURES", 3, 1, 10),
            circuit_cooldown_seconds=_bounded_float("MARI_INTELLIGENCE_CIRCUIT_COOLDOWN_SECONDS", 30.0, 5.0, 300.0),
        )

    def configured(self) -> bool:
        if not self.base_url or not self.api_key:
            return False
        parsed = urlparse(self.base_url)
        local_http = parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        return parsed.scheme == "https" or local_http


def _bounded_float(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return min(max(value, minimum), maximum)


def _bounded_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return min(max(value, minimum), maximum)


@dataclass
class MariResult:
    answer: str
    request_id: str
    status: str
    fallback_used: bool
    model: Optional[str] = None
    upstream_request_id: Optional[str] = None
    error_code: Optional[str] = None
    usage: Optional[dict[str, Any]] = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "requestId": self.request_id,
            "status": self.status,
            "fallbackUsed": self.fallback_used,
            "model": self.model,
            "upstreamRequestId": self.upstream_request_id,
            "errorCode": self.error_code,
            "usage": self.usage,
        }


class MariIntelligenceClient:
    """Small async adapter with safe diagnostics and a process-local breaker."""

    def __init__(self, config: Optional[MariConfig] = None, transport: Any = None):
        self.config = config or MariConfig.from_env()
        self._transport = transport
        self._failures = 0
        self._open_until = 0.0
        self._half_open_probe = False
        self._lock = asyncio.Lock()

    def diagnostics(self) -> dict[str, Any]:
        now = time.monotonic()
        return {
            "configured": self.config.configured(),
            "endpoint": f"{self.config.base_url}{API_PATH}" if self.config.base_url else None,
            "credentialConfigured": bool(self.config.api_key),
            "timeoutSeconds": self.config.timeout_seconds,
            "circuit": "open" if now < self._open_until else ("half_open" if self._open_until else "closed"),
            "consecutiveFailures": self._failures,
        }

    async def query(self, prompt: str, request_id: Optional[str] = None) -> MariResult:
        correlation_id = request_id or f"company_mari_{uuid.uuid4().hex}"
        clean_prompt = str(prompt or "").strip()
        if not clean_prompt:
            return self._fallback(correlation_id, "QUERY_REQUIRED")
        if len(clean_prompt) > 12000:
            return self._fallback(correlation_id, "QUERY_TOO_LARGE")
        if not self.config.configured():
            return self._fallback(correlation_id, "MARI_NOT_CONFIGURED")

        async with self._lock:
            now = time.monotonic()
            if self._open_until and now < self._open_until:
                return self._fallback(correlation_id, "MARI_CIRCUIT_OPEN")
            if self._open_until and now >= self._open_until:
                if self._half_open_probe:
                    return self._fallback(correlation_id, "MARI_CIRCUIT_HALF_OPEN")
                self._half_open_probe = True

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Request-Id": correlation_id,
        }
        payload = {"query": clean_prompt, "responseFormat": "text"}
        timeout = httpx.Timeout(self.config.timeout_seconds)
        last_error = "MARI_UPSTREAM_ERROR"

        for attempt in range(self.config.max_connect_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
                    response = await client.post(
                        f"{self.config.base_url}{API_PATH}",
                        headers=headers,
                        json=payload,
                    )
                if response.status_code >= 500:
                    last_error = "MARI_UPSTREAM_5XX"
                    await self._record_failure()
                    return self._fallback(correlation_id, last_error)
                if response.status_code != 200:
                    last_error = f"MARI_UPSTREAM_HTTP_{response.status_code}"
                    await self._record_failure()
                    return self._fallback(correlation_id, last_error)

                data = response.json()
                if not isinstance(data, dict) or data.get("success") is not True:
                    await self._record_failure()
                    return self._fallback(correlation_id, "MARI_INVALID_RESPONSE")

                answer = data.get("answer")
                if not isinstance(answer, str) or not answer.strip():
                    await self._record_failure()
                    return self._fallback(correlation_id, "MARI_EMPTY_RESPONSE")

                # The upstream service may itself return a deterministic fallback.
                if data.get("fallbackUsed") is True or data.get("modelSucceeded") is False:
                    await self._record_failure()
                    return self._fallback(correlation_id, "MARI_MODEL_FALLBACK")

                await self._record_success()
                return MariResult(
                    answer=answer,
                    request_id=correlation_id,
                    status="ok",
                    fallback_used=False,
                    model=data.get("model"),
                    upstream_request_id=data.get("requestId"),
                    usage=data.get("usage") if isinstance(data.get("usage"), dict) else None,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                last_error = "MARI_CONNECT_ERROR"
                if attempt < self.config.max_connect_retries:
                    continue
                logger.warning("Mari connection failed; correlation_id=%s type=%s", correlation_id, type(exc).__name__)
                await self._record_failure()
                return self._fallback(correlation_id, last_error)
            except (httpx.TimeoutException, httpx.RequestError, ValueError) as exc:
                # Do not retry read timeouts or ambiguous failures: the upstream
                # model may already have processed and charged for the request.
                logger.warning("Mari request failed; correlation_id=%s type=%s", correlation_id, type(exc).__name__)
                await self._record_failure()
                return self._fallback(correlation_id, "MARI_REQUEST_FAILED")
            except Exception as exc:  # defensive boundary around external service
                logger.exception("Unexpected Mari adapter failure; correlation_id=%s", correlation_id)
                await self._record_failure()
                return self._fallback(correlation_id, "MARI_ADAPTER_ERROR")

        return self._fallback(correlation_id, last_error)

    async def _record_failure(self) -> None:
        async with self._lock:
            self._failures += 1
            if self._failures >= self.config.failure_threshold:
                self._open_until = time.monotonic() + self.config.circuit_cooldown_seconds
            self._half_open_probe = False

    async def _record_success(self) -> None:
        async with self._lock:
            self._failures = 0
            self._open_until = 0.0
            self._half_open_probe = False

    @staticmethod
    def _fallback(request_id: str, code: str) -> MariResult:
        return MariResult(
            answer=FALLBACK_MESSAGE,
            request_id=request_id,
            status="degraded",
            fallback_used=True,
            error_code=code,
        )
