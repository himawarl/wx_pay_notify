from __future__ import annotations

import time
from typing import Any

import requests

from wx_pay_notify.notify.retry import exponential_backoff
from wx_pay_notify.utils.logger import get_logger

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
logger = get_logger(__name__)


class HttpNotifier:
    def __init__(
        self,
        post_url: str,
        *,
        api_token: str | None = None,
        timeout: float = 10.0,
        max_retries: int = 10,
        retry_delay: float = 1.0,
    ) -> None:
        self.post_url = post_url
        self.api_token = api_token
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def send(self, payload: dict[str, Any]) -> Any:
        session = requests.Session()
        session.trust_env = False
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                response = session.post(
                    self.post_url,
                    json=payload,
                    headers=self._headers(),
                    timeout=self.timeout,
                )
                if response.status_code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                    self._sleep_before_retry(attempt + 1, f"status={response.status_code}")
                    continue
                response.raise_for_status()
                return self._parse_response(response)
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                self._sleep_before_retry(attempt + 1, str(exc))

        if last_error:
            raise last_error
        raise RuntimeError("HTTP notify failed")

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return headers

    def _parse_response(self, response: requests.Response) -> Any:
        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type.lower():
            return response.json()
        return {"status_code": response.status_code, "text": response.text}

    def _sleep_before_retry(self, next_attempt: int, reason: str) -> None:
        delay = exponential_backoff(self.retry_delay, next_attempt)
        logger.warning(
            "notify retry scheduled next_attempt=%s max_retries=%s delay=%ss reason=%s",
            next_attempt,
            self.max_retries,
            delay,
            reason,
        )
        time.sleep(delay)
