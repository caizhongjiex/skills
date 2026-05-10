from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .models import OutlineReference, ReviewError


@dataclass
class OutlineConfig:
    base_url: str
    oidc_url: str
    username: str
    password: str


class OutlineClient:
    def __init__(self, config: OutlineConfig):
        self.config = config
        self.cookie_file = Path(tempfile.mkdtemp()) / "outline.cookies"

    def _curl(self, *args: str) -> str:
        cmd = [
            "curl",
            "-sS",
            "-L",
            "-c",
            str(self.cookie_file),
            "-b",
            str(self.cookie_file),
            *args,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise ReviewError("network_error", result.stderr.strip() or "Outline curl 请求失败")
        return result.stdout

    def login(self) -> None:
        page_html = self._curl(self.config.oidc_url)
        soup = BeautifulSoup(page_html, "html.parser")
        form = soup.find("form")
        if not form or not form.get("action"):
            raise ReviewError("auth_error", "未找到 Outline OIDC 登录表单。")
        action_url = urljoin(self.config.oidc_url, form["action"])
        payload = {
            "username": self.config.username,
            "password": self.config.password,
            "credentialId": "",
        }
        for node in form.select("input[name]"):
            name = node.get("name")
            if name not in payload:
                payload[name] = node.get("value", "")
        args = []
        for key, value in payload.items():
            args.extend(["--data-urlencode", f"{key}={value}"])
        self._curl(*args, action_url)

    def _post_json(self, path: str, payload: dict) -> dict:
        self.login()
        response = self._curl(
            "-H",
            "Content-Type: application/json",
            "-X",
            "POST",
            "-d",
            json.dumps(payload, ensure_ascii=False),
            urljoin(self.config.base_url, path),
        )
        try:
            return json.loads(response)
        except json.JSONDecodeError as exc:
            raise ReviewError("schema_error", f"Outline 返回了非 JSON 内容：{exc}") from exc

    def search_documents(self, query: str, limit: int = 5) -> list[OutlineReference]:
        data = self._post_json("/api/documents.search", {"query": query, "limit": limit})
        refs = []
        for item in data.get("data", [])[:limit]:
            document = item.get("document") or {}
            refs.append(
                OutlineReference(
                    title=document.get("title", ""),
                    url=document.get("url", ""),
                    context=item.get("context") or document.get("text", "")[:200],
                )
            )
        return refs

    def fetch_document_info(self, document_id: str) -> dict:
        return self._post_json("/api/documents.info", {"id": document_id})
