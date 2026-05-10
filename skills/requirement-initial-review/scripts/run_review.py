from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.learning_engine import load_special_checks
from scripts.models import ReviewContext, ReviewResult
from scripts.outline_client import OutlineClient, OutlineConfig
from scripts.report_builder import build_bundle, dump_summary_json
from scripts.repo_analyzer import analyze_repo, route_domain
from scripts.zentao_client import ZentaoClient, ZentaoConfig

DEFAULT_OUTPUT_DIR = Path(
    os.environ.get(
        "REQUIREMENT_REVIEW_OUTPUT_DIR",
        "/Users/xiaoshi/Documents/code/AI/requirement-review",
    )
)


def build_default_result(title: str, description: str, domain: str) -> ReviewResult:
    if domain == "gis":
        return ReviewResult(
            conclusion="有条件通过",
            product_judgment="优先判断现有 GIS 产品能力是否需要迁移到项目仓库后再做展示层调整。",
            scope=f"围绕《{title}》涉及的 GIS 页面、交互和数据展示做增量改造。",
            implementation="沿用现有入口和页面结构，优先复用已有组件与接口，新增展示分项和必要的服务适配。",
            dependencies="需要确认第三方接口、测试环境和统计口径。",
            version_strategy="优先在项目仓库落地，稳定后评估是否回收产品。",
            effort_breakdown={"需求设计": "1h", "需求开发": "6h", "联调验收": "2h"},
            risks=["当前结果为脚本化初评，仍需人工确认关键依赖。"],
        )
    return ReviewResult(
        conclusion="有条件通过",
        product_judgment="优先判断是否应抽象成外勤产品规则能力，而不是只做项目定制。",
        scope=f"围绕《{title}》涉及的外勤规则、页面和接口做增量改造。",
        implementation="优先复用现有排班、任务和规则配置能力，必要时补前后端兼容改造。",
        dependencies="需要确认产品版本、项目版本、向下兼容范围和接口影响。",
        version_strategy="优先在产品版本实现，并明确是否需要回收到项目版本。",
        effort_breakdown={"需求设计": "1h", "前后端改造": "6h", "联调验收": "2h"},
        risks=["当前结果为脚本化初评，仍需人工确认关键依赖。"],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="按需求号生成初评报告")
    parser.add_argument("--story-id", required=True)
    parser.add_argument("--domain", choices=["gis", "patrol"])
    parser.add_argument("--prepare-writeback", action="store_true")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    args = parser.parse_args()

    zentao = ZentaoClient(
        ZentaoConfig(
            base_url=os.environ["REQUIREMENT_REVIEW_ZENTAO_BASE_URL"],
            username=os.environ["REQUIREMENT_REVIEW_ZENTAO_USER"],
            password=os.environ["REQUIREMENT_REVIEW_ZENTAO_PASSWORD"],
        )
    )
    outline = OutlineClient(
        OutlineConfig(
            base_url=os.environ["REQUIREMENT_REVIEW_OUTLINE_BASE_URL"],
            oidc_url=os.environ["REQUIREMENT_REVIEW_OUTLINE_OIDC_URL"],
            username=os.environ["REQUIREMENT_REVIEW_OUTLINE_USER"],
            password=os.environ["REQUIREMENT_REVIEW_OUTLINE_PASSWORD"],
        )
    )

    story = zentao.fetch_story(args.story_id)
    domain = route_domain(story.title, story.description, args.domain)
    special_checks = load_special_checks(domain, story.title, story.description)
    knowledge_refs = outline.search_documents(story.title, limit=5)
    repo_refs = analyze_repo(domain, story.title, story.description, max_hits=8)
    context = ReviewContext(
        story_id=story.story_id,
        title=story.title,
        description=story.description,
        domain=domain,
        review_type="product_migration" if domain == "gis" else "product_feature",
        special_checks=special_checks,
        knowledge_refs=knowledge_refs,
        repo_refs=repo_refs,
    )
    result = build_default_result(story.title, story.description, domain)
    bundle = build_bundle(context, result)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{args.story_id}-report.md").write_text(bundle.report, encoding="utf-8")
    (output_dir / f"{args.story_id}-remark.md").write_text(bundle.remark, encoding="utf-8")
    (output_dir / f"{args.story_id}-summary.json").write_text(
        dump_summary_json(bundle),
        encoding="utf-8",
    )

    if args.prepare_writeback:
        print("\n--- WRITEBACK READY ---")
        print(bundle.remark)


if __name__ == "__main__":
    main()
