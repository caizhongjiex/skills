from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup

from .models import ReviewError, StoryData


@dataclass
class ZentaoConfig:
    base_url: str
    username: str
    password: str


class ZentaoClient:
    def __init__(self, config: ZentaoConfig):
        self.config = config
        self.cookie_file = Path(tempfile.mkdtemp()) / "zentao.cookies"

    def _curl(self, *args: str) -> str:
        cmd = [
            "curl",
            "-sS",
            "-c",
            str(self.cookie_file),
            "-b",
            str(self.cookie_file),
            *args,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise ReviewError("network_error", result.stderr.strip() or "curl 请求失败")
        return result.stdout

    def login(self) -> None:
        login_url = f"{self.config.base_url}/user-login.html"
        payload = (
            f"account={quote_plus(self.config.username)}&"
            f"password={quote_plus(self.config.password)}&"
            "keepLogin%5B%5D=on&referer=%2Fzentao%2Fmy%2F"
        )
        self._curl("-d", payload, login_url)

    def fetch_story_html(self, story_id: str) -> str:
        self.login()
        return self._curl(f"{self.config.base_url}/story-view-{story_id}.html")

    def fetch_story(self, story_id: str) -> StoryData:
        html = self.fetch_story_html(story_id)
        soup = BeautifulSoup(html, "html.parser")
        header = soup.select_one("main .detail-content") or soup.select_one(".main-content")
        title_block = soup.find(string=re.compile(rf"^{story_id}$"))
        title = ""
        if title_block:
            text = title_block.parent.get_text(" ", strip=True)
            title = text.replace(story_id, "", 1).strip()
        if not title:
            heading = soup.select_one("main .panel-heading") or soup.select_one("main .page-title")
            title = heading.get_text(" ", strip=True) if heading else f"story-{story_id}"

        detail_titles = soup.find_all(class_="detail-title")
        description = ""
        for node in detail_titles:
            if node.get_text(strip=True) == "需求描述":
                content = node.find_next_sibling(class_="detail-content")
                description = content.get_text("\n", strip=True) if content else ""
                break
        if not description and header:
            description = header.get_text("\n", strip=True)

        remarks = []
        for item in soup.select(".history .changes li, .panel-body .histories li, .detail-content li"):
            text = item.get_text("\n", strip=True)
            if "记录评审结果" in text or "添加备注" in text or "编辑" in text:
                remarks.append(text)

        images = [link.get("href") for link in soup.select("a[href*='file-read-']")]
        return StoryData(
            story_id=story_id,
            title=title,
            description=description,
            remarks=remarks,
            images=[url for url in images if url],
            html=html,
        )

    def fetch_latest_human_remark(self, story_id: str) -> str:
        story = self.fetch_story(story_id)
        for remark in reversed(story.remarks):
            if "AI 自动分析结论" not in remark:
                return remark
        raise ReviewError("learning_diff_error", "未找到可学习的人工最终备注。")

    def fetch_latest_remark(self, story_id: str) -> str:
        story = self.fetch_story(story_id)
        if not story.remarks:
            raise ReviewError("writeback_error", "当前需求没有可读取的备注。")
        return story.remarks[-1]

    def write_remark(self, story_id: str, remark: str) -> None:
        story = self.fetch_story(story_id)
        soup = BeautifulSoup(story.html, "html.parser")
        form = soup.find("form", action=re.compile(rf"action-comment-story-{story_id}\.html"))
        if not form:
            raise ReviewError("writeback_error", "未找到禅道备注表单。")

        action = form.get("action")
        if not action:
            raise ReviewError("writeback_error", "禅道备注表单缺少 action。")
        action_url = urljoin(self.config.base_url + "/", action.lstrip("/"))

        uid_input = form.find("input", attrs={"name": "uid"})
        if not uid_input or not uid_input.get("value"):
            raise ReviewError("writeback_error", "禅道备注表单缺少 uid。")

        payload = (
            f"uid={quote_plus(uid_input['value'])}&"
            f"comment={quote_plus(remark)}"
        )
        self._curl("-d", payload, action_url)

        latest_remark = self.fetch_latest_remark(story_id)
        if remark.splitlines()[0] not in latest_remark:
            raise ReviewError("writeback_error", "备注提交后未能在页面中确认写回结果。")
