from __future__ import annotations
import os
import time
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class RpcError(RuntimeError):
    pass

class SolanaRpcClient:
    def __init__(self, url: str, timeout: float = 20.0):
        self.url = url
        self.timeout = timeout
        self.session = requests.Session()
        self._id = 0
        # requests will handle gzip automatically when server supports it
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip",
        })

    @retry(
        retry=retry_if_exception_type((requests.RequestException, RpcError)),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=10),
        stop=stop_after_attempt(6),
        reraise=True,
    )
    def call(self, method: str, params=None):
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            payload["params"] = params

        r = self.session.post(self.url, json=payload, timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        if "error" in data and data["error"]:
            raise RpcError(f"RPC error for {method}: {data['error']}")
        return data.get("result")
