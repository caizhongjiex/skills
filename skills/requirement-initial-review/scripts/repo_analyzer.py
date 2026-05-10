from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .models import ReferenceArtifact, ReviewError


DOMAIN_ROOTS = {
    "gis": Path("/Users/xiaoshi/Documents/code/WebGIS"),
    "patrol": Path("/Users/xiaoshi/Documents/code/patrol"),
}


def route_domain(title: str, description: str, domain_hint: str | None = None) -> str:
    if domain_hint in DOMAIN_ROOTS:
        return domain_hint
    text = f"{title}\n{description}".lower()
    gis_hits = sum(word in text for word in ("gis", "webgis", "地图", "管网", "图层", "一张图"))
    patrol_hits = sum(word in text for word in ("外勤", "巡检", "排班", "任务", "作业对象", "反馈"))
    if gis_hits == patrol_hits == 0:
        raise ReviewError("insufficient_evidence", "无法根据需求内容判断业务域，请补充 domain_hint。")
    return "gis" if gis_hits >= patrol_hits else "patrol"


def extract_keywords(title: str, description: str) -> list[str]:
    raw = re.findall(r"[\w\u4e00-\u9fff/.-]{2,}", f"{title} {description}")
    stop_words = {"需要", "支持", "功能", "页面", "系统", "项目", "进行", "修改", "优化", "需求", "产品"}
    keywords = []
    for token in raw:
        if token in stop_words:
            continue
        if token not in keywords:
            keywords.append(token)
    return keywords[:12]


def extract_reference_artifacts(repo_name: str, root: Path, keywords: list[str], max_hits: int = 10) -> list[ReferenceArtifact]:
    if not root.exists():
        raise ReviewError("insufficient_evidence", f"代码仓库不存在：{root}")
    safe_keywords = [kw for kw in keywords if kw.strip()]
    if not safe_keywords:
        return []
    pattern = "|".join(re.escape(kw) for kw in safe_keywords)
    cmd = ["rg", "-n", "-i", "--max-count", str(max_hits), pattern, str(root)]
    result = subprocess.run(cmd, capture_output=True, text=False, check=False)
    if result.returncode not in (0, 1):
        stderr = result.stderr.decode("utf-8", errors="replace").strip()
        raise ReviewError("network_error", stderr or "rg 执行失败")
    stdout = result.stdout.decode("utf-8", errors="replace")
    refs: list[tuple[int, ReferenceArtifact]] = []
    line_pattern = re.compile(r"^(.*?):(\d+):(.*)$")
    for line in stdout.splitlines():
        match = line_pattern.match(line)
        if not match:
            continue
        file_path, line_no, snippet = match.groups()
        clean_snippet = snippet.strip()
        score = 0
        lower_snippet = clean_snippet.lower()
        score += sum(2 for kw in safe_keywords if kw.lower() in lower_snippet)
        if "/api/" in clean_snippet or "http" in clean_snippet:
            score += 3
        if "return" in clean_snippet or "url" in clean_snippet.lower():
            score += 1
        refs.append(
            (
                score,
                ReferenceArtifact(
                    repo=repo_name,
                    file=file_path,
                    line=int(line_no),
                    summary=f"命中关键词：{', '.join(safe_keywords[:3])}",
                    snippet=clean_snippet,
                ),
            )
        )
    refs.sort(key=lambda item: (-item[0], item[1].file, item[1].line or 0))
    return [ref for _, ref in refs[:max_hits]]


def analyze_repo(domain: str, title: str, description: str, max_hits: int = 8) -> list[ReferenceArtifact]:
    root = DOMAIN_ROOTS[domain]
    keywords = extract_keywords(title, description)
    return extract_reference_artifacts(domain, root, keywords, max_hits=max_hits)
