import json
import os
from typing import Any, Dict, Optional

import requests


class MCPClient:
    def __init__(self, base_url: Optional[str] = None, timeout: int = 60):
        self.base_url = base_url or os.environ.get('MCP_URL', 'http://localhost:3000')
        self.timeout = timeout

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}/rpc"
        r = requests.post(url, json={"method": method, "params": params or {}}, timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        if not data.get('ok'):
            raise RuntimeError(data.get('error') or 'RPC error')
        return data.get('result')

    def navigate(self, url: str, wait_until: str = 'networkidle', timeout_ms: int = 30000) -> Dict[str, Any]:
        return self._rpc('navigate', {"url": url, "options": {"waitUntil": wait_until, "timeout": timeout_ms}})

    def click(self, selector: str, timeout_ms: int = 5000) -> None:
        return self._rpc('click', {"selector": selector, "options": {"timeout": timeout_ms}})

    def wait_for(self, selector: str, timeout_ms: int = 30000, state: str = 'visible') -> None:
        return self._rpc('waitForSelector', {"selector": selector, "options": {"timeout": timeout_ms, "state": state}})

    def evaluate(self, script: str) -> Any:
        return self._rpc('evaluate', {"script": script})

    def get_outer_html(self) -> str:
        return self.evaluate('document.documentElement.outerHTML')

    def screenshot(self, path: str, full_page: bool = True, img_type: str = 'png', quality: Optional[int] = 90) -> None:
        opts: Dict[str, Any] = {"path": path, "fullPage": full_page, "type": img_type}
        if img_type == 'jpeg' and quality is not None:
            opts["quality"] = quality
        self._rpc('screenshot', {"options": opts})

    def set_headers(self, headers: Dict[str, str]) -> None:
        self._rpc('setExtraHTTPHeaders', {"headers": headers})
