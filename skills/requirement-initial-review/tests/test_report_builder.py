import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.models import (
    OutlineReference,
    ReferenceArtifact,
    ReviewContext,
    ReviewResult,
)
from scripts.report_builder import build_report, build_zentao_remark


class ReportBuilderTest(unittest.TestCase):
    def test_report_includes_special_checks_and_reference_sections(self) -> None:
        context = ReviewContext(
            story_id="38251",
            title="爆管分析展示效果修改",
            description="按分析目标详情、关阀列表、影响用户统计、影响区域用户展示。",
            domain="gis",
            review_type="product_migration",
            special_checks=["检查第三方用户查询接口是否可用"],
            knowledge_refs=[
                OutlineReference(
                    title="爆管分析功能设计",
                    url="/doc/gis-abc",
                    context="包含影响用户统计和区域用户列表设计。",
                )
            ],
            repo_refs=[
                ReferenceArtifact(
                    repo="WebGIS",
                    file="/Users/xiaoshi/Documents/code/WebGIS/pipenet-function-gis/src/pages/defaultLayerManager/service/map.js",
                    summary="爆管分析地图调用入口",
                    line=12,
                    kind="file_hit",
                    snippet="appendMultipleMap(tempLayer, callback)",
                )
            ],
        )
        result = ReviewResult(
            conclusion="有条件通过",
            product_judgment="现有产品能力迁移到项目仓库并调整展示结构。",
            scope="改造爆管分析侧边栏展示，不改变点选设备交互。",
            implementation="沿用现有爆管分析入口，新增侧边栏分项展示结构。",
            dependencies="需客户提供用户查询接口测试环境。",
            version_strategy="先在项目仓库实现，稳定后评估回收产品。",
            effort_breakdown={
                "需求设计": "1h",
                "功能迁移": "2h",
                "需求开发": "8h",
            },
            risks=["短信发送责任方未确认"],
        )

        report = build_report(context, result)

        self.assertIn("本次特别检查项", report)
        self.assertIn("检查第三方用户查询接口是否可用", report)
        self.assertIn("实现参考", report)
        self.assertIn("爆管分析地图调用入口", report)
        self.assertIn("知识库参考", report)

    def test_zentao_remark_always_includes_ai_disclaimer(self) -> None:
        result = ReviewResult(
            conclusion="确认通过",
            product_judgment="补齐产品规则能力。",
            scope="排班支持仅选节假日。",
            implementation="新增工作日作为休息日规则。",
            dependencies="需要确认计划分派时间是否受影响。",
            version_strategy="在产品版本开发后回收。",
            effort_breakdown={"前端页面改造": "4h", "服务端接口改造": "4h"},
            risks=[],
        )

        remark = build_zentao_remark(result)

        self.assertIn("以下内容为 AI 自动分析结论，仅供参考，以最终人工评审为准。", remark)
        self.assertIn("工时评估", remark)


if __name__ == "__main__":
    unittest.main()
