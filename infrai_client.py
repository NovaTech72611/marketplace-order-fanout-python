import os
import time
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


class InfraiClient:
    def __init__(self, session: requests.Session | None = None, queue: str = "marketplace-notifications"):
        self.session = session or requests.Session()
        self.queue = queue
        self.base_url = "https://api.infrai.cc"
        self.key = os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, payload: dict | None = None, request_key: str | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self.key}"}
        if request_key:
            headers["Idempotency-Key"] = request_key
        for attempt in range(4):
            response = self.session.request(method, self.base_url + path, json=payload, headers=headers, timeout=30)
            envelope = response.json()
            if envelope.get("ok"):
                return envelope.get("data") or {}
            error = envelope.get("error") or {}
            if response.status_code == 429 and attempt < 3:
                delay = response.headers.get("Retry-After")
                time.sleep(float(delay) if delay else 2**attempt)
                continue
            if response.status_code < 500:
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            response.raise_for_status()
        raise RuntimeError("request retries exhausted")

    def create_queue(self, request_key: str = "marketplace-notifications") -> dict:
        return self._request("POST", "/v1/queue/create", {"name": self.queue}, request_key)

    def publish(self, payload: dict, request_key: str) -> dict:
        return self._request("POST", "/v1/queue/publish", {"queue": self.queue, "payload": payload}, request_key)

    def consume(self, max_messages: int = 10, visibility_timeout: int = 30) -> dict:
        return self._request("POST", "/v1/queue/consume", {"queue": self.queue, "max_messages": max_messages, "visibility_timeout": visibility_timeout})

    def ack(self, message_id: str) -> dict:
        return self._request("POST", "/v1/queue/ack", {"queue": self.queue, "message_id": message_id})

    def schedule(self, cron_expr: str, task: str, request_key: str = "marketplace-notification-cron") -> dict:
        return self._request("POST", "/v1/cron/create", {"cron_expr": cron_expr, "task": task}, request_key)
