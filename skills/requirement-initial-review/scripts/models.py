from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


AI_DISCLAIMER = "以下内容为 AI 自动分析结论，仅供参考，以最终人工评审为准。"


class ReviewError(RuntimeError):
    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type


@dataclass
class OutlineReference:
    title: str
    url: str
    context: str


@dataclass
class ReferenceArtifact:
    repo: str
    file: str
    summary: str
    line: int | None = None
    kind: str = "file_hit"
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewContext:
    story_id: str
    title: str
    description: str
    domain: str
    review_type: str
    special_checks: list[str] = field(default_factory=list)
    knowledge_refs: list[OutlineReference] = field(default_factory=list)
    repo_refs: list[ReferenceArtifact] = field(default_factory=list)


@dataclass
class ReviewResult:
    conclusion: str
    product_judgment: str
    scope: str
    implementation: str
    dependencies: str
    version_strategy: str
    effort_breakdown: dict[str, str]
    risks: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StoryData:
    story_id: str
    title: str
    description: str
    remarks: list[str]
    images: list[str] = field(default_factory=list)
    html: str = ""


@dataclass
class ReviewBundle:
    context: ReviewContext
    result: ReviewResult
    report: str
    remark: str
    structured_summary: dict[str, Any]
