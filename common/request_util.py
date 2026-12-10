"""HTTP 请求封装。

统一做四件事：
1. 用 requests.Session 复用连接、统一 base_url；
2. 自动拼 token 请求头；
3. 记录请求/响应日志（含耗时）；
4. 把请求和响应挂到 Allure 报告里，失败时可以直接看现场。
"""
import json
import time
from dataclasses import dataclass
from typing import Any

import allure
import requests
from requests.exceptions import RequestException

from common.logger import logger


@dataclass
class ApiResult:
    """统一的接口返回对象，断言时只关注 status_code / body / elapsed_ms。"""

    status_code: int
    body: Any
    text: str
    elapsed_ms: float


class HttpClient:
    def __init__(self, base_url: str, timeout: float = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def request(self, method: str, path: str, token: str | None = None, **kwargs) -> ApiResult:
        url = path if path.startswith(("http://", "https://")) else self.base_url + path
        headers = dict(kwargs.pop("headers", {}))
        if token:
            headers["Authorization"] = f"Bearer {token}"

        payload = kwargs.get("json") if "json" in kwargs else kwargs.get("data")
        logger.info(f"--> {method.upper()} {url} {self._short(payload)}")

        start = time.perf_counter()
        try:
            resp = self.session.request(
                method.upper(), url, headers=headers, timeout=self.timeout, **kwargs
            )
        except RequestException as exc:
            logger.error(f"请求异常: {exc}")
            raise
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(f"<-- {resp.status_code} {elapsed_ms:.0f}ms {resp.text[:300]}")

        self._attach_allure(method, url, payload, resp, elapsed_ms)

        try:
            body = resp.json()
        except ValueError:
            body = {}
        return ApiResult(resp.status_code, body, resp.text, elapsed_ms)

    def get(self, path: str, **kwargs) -> ApiResult:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> ApiResult:
        return self.request("POST", path, **kwargs)

    @staticmethod
    def _short(payload: Any) -> str:
        if payload is None:
            return ""
        try:
            return json.dumps(payload, ensure_ascii=False)[:300]
        except (TypeError, ValueError):
            return str(payload)[:300]

    @staticmethod
    def _attach_allure(method: str, url: str, payload: Any, resp, elapsed_ms: float) -> None:
        """把请求和响应挂到 Allure 报告，报告里能直接看到请求现场。"""
        try:
            allure.attach(f"{method.upper()} {url}", "接口请求", allure.attachment_type.TEXT)
            if payload is not None:
                allure.attach(
                    json.dumps(payload, ensure_ascii=False, indent=2),
                    "请求参数",
                    allure.attachment_type.JSON,
                )
            allure.attach(
                f"HTTP {resp.status_code} | {elapsed_ms:.0f} ms",
                "响应状态",
                allure.attachment_type.TEXT,
            )
            allure.attach(resp.text, "响应内容", allure.attachment_type.JSON)
        except Exception:
            # 报告附件失败不能影响用例执行
            pass
