from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.models import ReviewError, ReviewResult


MEMORY_DIR = Path(__file__).resolve().parent.parent / "memory"
MEMORY_FILE = MEMORY_DIR / "review_memory.jsonl"
PATTERNS_FILE = MEMORY_DIR / "review_patterns.md"


def compare_ai_and_human(
    story_id: str,
    domain: str,
    title: str,
    ai_result: ReviewResult,
    human_remark: str,
) -> dict[str, Any]:
    human_text = human_remark.strip()
    if len(human_text) < 20:
        raise ValueError("人工备注信息过短，无法形成有效学习。")

    diff_types: list[str] = []
    lesson_parts: list[str] = []
    lower_human = human_text.lower()

    if ("接口" in human_text or "第三方" in human_text or "测试环境" in human_text) and ai_result.dependencies in ("无", "", None):
        diff_types.append("dependency_miss")
        lesson_parts.append("人工评审补充了接口或外部依赖，AI 初评需要更强制地检查外部依赖。")
    if "兼容" in human_text and "兼容" not in ai_result.dependencies and "兼容" not in ai_result.implementation:
        diff_types.append("compatibility_miss")
        lesson_parts.append("人工评审强调了向下兼容，后续初评需要显式检查兼容影响。")
    if "产品" in human_text and "项目" in human_text and "产品" not in ai_result.version_strategy:
        diff_types.append("product_judgment_miss")
        lesson_parts.append("人工评审同时判断了产品与项目落点，AI 初评需要更明确版本归属。")
    if "待" in human_text and "确认" in human_text and not ai_result.risks:
        diff_types.append("evidence_weak")
        lesson_parts.append("人工评审补充了待确认项，AI 初评需要更保守地暴露不确定性。")
    if "工时" in human_text and len(ai_result.effort_breakdown) < 2:
        diff_types.append("effort_miss")
        lesson_parts.append("人工评审给出了更细的工时拆分，AI 初评应至少拆到设计、开发、联调、验收。")

    if not diff_types:
        diff_types.append("evidence_weak")
        lesson_parts.append("人工备注与 AI 结论差异不明显，保留为弱证据样本。")

    return {
        "story_id": story_id,
        "domain": domain,
        "title": title,
        "ai_conclusion": ai_result.to_dict(),
        "human_conclusion": human_text,
        "diff_types": diff_types,
        "lesson": "；".join(lesson_parts),
        "next_time_hint": build_next_time_hint(domain, diff_types),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def build_next_time_hint(domain: str, diff_types: list[str]) -> str:
    hints = []
    if "dependency_miss" in diff_types:
        hints.append("强制检查第三方接口、测试环境或客户依赖。")
    if "compatibility_miss" in diff_types:
        hints.append("显式说明兼容影响和向下兼容策略。")
    if "product_judgment_miss" in diff_types:
        hints.append("先判断产品版本、项目版本和是否回收产品。")
    if "effort_miss" in diff_types:
        hints.append("把联调和验收工时单独拆出。")
    if not hints:
        hints.append("保守输出待确认项。")
    prefix = "GIS" if domain == "gis" else "外勤"
    return f"{prefix}评审提示：{' '.join(hints)}"


def append_memory(entry: dict[str, Any]) -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    with MEMORY_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def load_memory_entries(domain: str | None = None) -> list[dict[str, Any]]:
    if not MEMORY_FILE.exists():
        return []
    entries = []
    for line in MEMORY_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if domain and item.get("domain") != domain:
            continue
        entries.append(item)
    return entries


def load_special_checks(domain: str, title: str, description: str) -> list[str]:
    text = f"{title}\n{description}"
    hints: list[str] = []
    for entry in load_memory_entries(domain):
        if any(token and token in text for token in (entry.get("title", ""), domain)):
            hints.append(entry.get("next_time_hint", ""))
    if PATTERNS_FILE.exists():
        for line in PATTERNS_FILE.read_text(encoding="utf-8").splitlines():
            if line.startswith("- "):
                hints.append(line[2:])
    deduped = []
    for hint in hints:
        if hint and hint not in deduped:
            deduped.append(hint)
    return deduped


def learn_from_remark(
    story_id: str,
    domain: str,
    title: str,
    ai_result: ReviewResult,
    human_remark: str,
) -> dict[str, Any]:
    if "AI 自动分析结论" in human_remark:
        raise ReviewError("learning_diff_error", "当前备注仍为 AI 生成版本，不能作为人工结论学习。")
    entry = compare_ai_and_human(story_id, domain, title, ai_result, human_remark)
    append_memory(entry)
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="从人工备注中学习")
    parser.add_argument("--story-id", required=True)
    parser.add_argument("--domain", choices=["gis", "patrol"], required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--ai-result-json", required=True)
    args = parser.parse_args()

    from scripts.zentao_client import ZentaoClient, ZentaoConfig

    ai_result = ReviewResult(**json.loads(args.ai_result_json))
    zentao = ZentaoClient(
        ZentaoConfig(
            base_url=os.environ["REQUIREMENT_REVIEW_ZENTAO_BASE_URL"],
            username=os.environ["REQUIREMENT_REVIEW_ZENTAO_USER"],
            password=os.environ["REQUIREMENT_REVIEW_ZENTAO_PASSWORD"],
        )
    )
    human_remark = zentao.fetch_latest_human_remark(args.story_id)
    entry = learn_from_remark(args.story_id, args.domain, args.title, ai_result, human_remark)
    print(json.dumps(entry, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
