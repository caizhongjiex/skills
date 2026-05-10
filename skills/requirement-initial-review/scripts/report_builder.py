from __future__ import annotations

import json

from .models import AI_DISCLAIMER, OutlineReference, ReferenceArtifact, ReviewBundle, ReviewContext, ReviewResult


def _format_outline_refs(refs: list[OutlineReference]) -> str:
    if not refs:
        return "- 无命中的知识库参考"
    lines = []
    for ref in refs:
        lines.append(f"- [{ref.title}]({ref.url})")
        lines.append(f"  - {ref.context}")
    return "\n".join(lines)


def _format_repo_refs(refs: list[ReferenceArtifact]) -> str:
    if not refs:
        return "- 无命中的代码参考"
    lines = []
    for ref in refs:
        location = ref.file if ref.line is None else f"{ref.file}:{ref.line}"
        lines.append(f"- {ref.summary}")
        lines.append(f"  - {location}")
        if ref.snippet:
            lines.append(f"  - `{ref.snippet}`")
    return "\n".join(lines)


def _format_effort(effort_breakdown: dict[str, str]) -> str:
    if not effort_breakdown:
        return "- 待评估"
    return "\n".join(f"- {name}：{hours}" for name, hours in effort_breakdown.items())


def build_zentao_remark(result: ReviewResult) -> str:
    lines = [
        AI_DISCLAIMER,
        "",
        "1、评审结论",
        f"{result.conclusion}",
        "",
        "2、改造思路",
        f"产品判断：{result.product_judgment}",
        f"改造范围：{result.scope}",
        f"实现参考：{result.implementation}",
        "",
        "3、依赖/待确认项",
        result.dependencies or "无",
        "",
        "4、工时评估",
    ]
    lines.extend(f"{name}：{hours}" for name, hours in result.effort_breakdown.items())
    if result.risks:
        lines.extend(["", "5、风险", *result.risks])
    return "\n".join(lines).strip()


def build_report(context: ReviewContext, result: ReviewResult) -> str:
    special_checks = (
        "\n".join(f"- {item}" for item in context.special_checks)
        if context.special_checks
        else "- 无特别检查项"
    )
    risks = "\n".join(f"- {item}" for item in result.risks) if result.risks else "- 无显式风险"
    sections = [
        f"# 需求初评报告：{context.title}",
        "",
        "## 需求目标重述",
        context.description,
        "",
        "## 产品判断",
        result.product_judgment,
        "",
        "## 改造范围",
        result.scope,
        "",
        "## 实现参考",
        result.implementation,
        "",
        "### 知识库参考",
        _format_outline_refs(context.knowledge_refs),
        "",
        "### 代码参考",
        _format_repo_refs(context.repo_refs),
        "",
        "## 外部依赖与待确认项",
        result.dependencies or "无",
        "",
        "## 版本与落点策略",
        result.version_strategy,
        "",
        "## 可行性结论",
        result.conclusion,
        "",
        "## 工时评估",
        _format_effort(result.effort_breakdown),
        "",
        "## 风险",
        risks,
        "",
        "## 本次特别检查项",
        special_checks,
        "",
        "## 禅道备注草稿",
        build_zentao_remark(result),
    ]
    return "\n".join(sections).strip()


def build_structured_summary(context: ReviewContext, result: ReviewResult, remark: str) -> dict:
    return {
        "story_id": context.story_id,
        "domain": context.domain,
        "review_type": context.review_type,
        "feasibility": result.conclusion,
        "affected_repos": sorted({ref.repo for ref in context.repo_refs}),
        "affected_modules": [ref.summary for ref in context.repo_refs],
        "knowledge_refs": [ref.__dict__ for ref in context.knowledge_refs],
        "code_refs": [ref.to_dict() for ref in context.repo_refs],
        "dependencies": result.dependencies,
        "open_questions": result.risks,
        "effort_breakdown": result.effort_breakdown,
        "remark_draft": remark,
        "zentao_disclaimer": AI_DISCLAIMER,
    }


def build_bundle(context: ReviewContext, result: ReviewResult) -> ReviewBundle:
    remark = build_zentao_remark(result)
    report = build_report(context, result)
    summary = build_structured_summary(context, result, remark)
    return ReviewBundle(
        context=context,
        result=result,
        report=report,
        remark=remark,
        structured_summary=summary,
    )


def dump_summary_json(bundle: ReviewBundle) -> str:
    return json.dumps(bundle.structured_summary, ensure_ascii=False, indent=2)
