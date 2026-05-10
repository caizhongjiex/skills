import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.learning_engine import compare_ai_and_human
from scripts.models import ReviewResult


class LearningEngineTest(unittest.TestCase):
    def test_compare_detects_dependency_miss(self) -> None:
        ai_result = ReviewResult(
            conclusion="确认通过",
            product_judgment="产品能力增强。",
            scope="支持仅选节假日。",
            implementation="前后端增加工作日按钮。",
            dependencies="无",
            version_strategy="产品版本实现。",
            effort_breakdown={"前端页面改造": "4h"},
            risks=[],
        )
        human_remark = """
1、增加工作日作为休息日的规则设置，以产品功能开发
2、研发设计时，需考虑计划分派的任务开始和结束时间是否受影响
3、服务端接口改造：向下兼容
"""

        memory_entry = compare_ai_and_human(
            story_id="38232",
            domain="patrol",
            title="巡检任务排班需要支持仅选节假日",
            ai_result=ai_result,
            human_remark=human_remark,
        )

        self.assertEqual(memory_entry["story_id"], "38232")
        self.assertIn("dependency_miss", memory_entry["diff_types"])
        self.assertIn("兼容", memory_entry["lesson"])

    def test_compare_rejects_too_short_human_remark(self) -> None:
        ai_result = ReviewResult(
            conclusion="确认通过",
            product_judgment="产品能力增强。",
            scope="支持仅选节假日。",
            implementation="前后端增加工作日按钮。",
            dependencies="无",
            version_strategy="产品版本实现。",
            effort_breakdown={"前端页面改造": "4h"},
            risks=[],
        )

        with self.assertRaises(ValueError):
            compare_ai_and_human(
                story_id="38232",
                domain="patrol",
                title="巡检任务排班需要支持仅选节假日",
                ai_result=ai_result,
                human_remark="确认通过",
            )


if __name__ == "__main__":
    unittest.main()
