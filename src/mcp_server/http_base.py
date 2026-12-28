"""
HTTP 基础客户端模块
httpx AsyncClient 单例（连接池、超时），封装 GET/POST/PUT/PATCH/DELETE
"""
import httpx
import json
from typing import Any, Optional
from .server_config import ERP_BASE_URL, ERP_SERVICE_TOKEN, HTTP_TIMEOUT, HTTP_MAX_CONNECTIONS
from .trace import trace_headers


async def _service_headers(request: httpx.Request) -> None:
    """连接池跨账号复用，禁止 ERP 返回的会话 Cookie 进入下一次请求。"""
    request.headers.pop("cookie", None)
    if ERP_SERVICE_TOKEN:
        if request.url.scheme != "https":
            raise RuntimeError("ERP 服务凭证只能通过 HTTPS 传输")
        request.headers["Authorization"] = f"Bearer {ERP_SERVICE_TOKEN}"


class ERPHttpClient:
    """ERP 后端 HTTP 客户端单例"""
    _instance: Optional['ERPHttpClient'] = None
    _client: Optional[httpx.AsyncClient] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=ERP_BASE_URL,
                event_hooks={"request": [_service_headers]},
                follow_redirects=False,
                trust_env=False,
                timeout=httpx.Timeout(HTTP_TIMEOUT),
                limits=httpx.Limits(
                    max_connections=HTTP_MAX_CONNECTIONS,
                    max_keepalive_connections=10,
                ),
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def get(self, path: str, params: Optional[dict] = None) -> dict:
        """GET 请求"""
        # 过滤掉 None 值的参数
        if params:
            params = {k: v for k, v in params.items() if v is not None}
        response = await self.client.get(path, params=params, headers=trace_headers())
        return self._handle_response(response)

    async def post(self, path: str, json_data: Optional[dict] = None, params: Optional[dict] = None) -> dict:
        """POST 请求"""
        if params:
            params = {k: v for k, v in params.items() if v is not None}
        response = await self.client.post(path, json=json_data, params=params, headers=trace_headers())
        return self._handle_response(response)

    async def put(self, path: str, json_data: Optional[dict] = None, params: Optional[dict] = None) -> dict:
        """PUT 请求"""
        if params:
            params = {k: v for k, v in params.items() if v is not None}
        response = await self.client.put(path, json=json_data, params=params, headers=trace_headers())
        return self._handle_response(response)

    async def patch(self, path: str, params: Optional[dict] = None) -> dict:
        """PATCH 请求"""
        if params:
            params = {k: v for k, v in params.items() if v is not None}
        response = await self.client.patch(path, params=params, headers=trace_headers())
        return self._handle_response(response)

    async def delete(self, path: str) -> dict:
        """DELETE 请求"""
        response = await self.client.delete(path, headers=trace_headers())
        return self._handle_response(response)

    def _handle_response(self, response: httpx.Response) -> dict:
        """统一响应处理"""
        status = response.status_code
        if status == 202:
            return {"code": 202, "message": "ERP 已受理，最终结果待核对", "data": None}
        if status == 204:
            return {"code": 204, "message": "success", "data": None}
        try:
            data = response.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {"code": status if status >= 400 else 502, "message": "ERP 返回无效响应", "data": None}
        if not response.is_success:
            return {"code": status, "message": f"ERP HTTP {status}", "data": None}
        return data

    async def close(self):
        """关闭客户端"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# 全局单例
erp_client = ERPHttpClient()
