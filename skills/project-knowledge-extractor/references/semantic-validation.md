# 关键事实反查

阶段 2 逐功能从源码和测试提取短句，保留作用对象、触发条件、否定词、值、单位。按功能编号写入系统临时目录的 UTF-8 JSON，证据路径和符号留在追踪记录中。写正文前固定清单，禁止从成稿反推清单。以下为合成示例。

```json
{
  "features": {
    "F-QRY-01": {
      "level": "L3",
      "traits": ["special", "calculation"],
      "facts": {
        "behavior": ["结果按年度展示"],
        "initialization": ["首次进入默认选择当前年度"],
        "interaction": ["同年切月不重新请求预测", "切换年份重新请求预测"],
        "special": ["预测请求固定 type=YS"],
        "calculation": ["占比按档位数量除以总数计算"]
      }
    }
  }
}
```

- 04 功能表每个编号对应一条记录和 01 唯一的 `#### 功能编号 功能名` 章节。L1 要求 behavior，L2 再加 interaction，L3 再加 initialization。traits 列出实际涉及的 interaction、calculation、special、permission、lifecycle，每项都要有同名非空短句数组。其他事实放入 other 组。简单功能用一段正文即可。
- 合并和润色后执行 `python3 -B scripts/audit_knowledge.py "<candidate_dir>" --project-root "<project_root>" --facts-file "<temp_json>" --format json`。可同时传 --state-file。正式目录复验用同一份清单。纯结构检查可省略 --facts-file。局部更新须报告未复核范围。
- 脚本检查编号和分级必填项，逐条在所属章节的单行正文中匹配连续短句，忽略反引号、标题、注释和围栏示例。缺项或改写仅提示。按编号、组名、序号回查源码，保留准确表述。只有证据或原记录确有变化才修订清单。无 Python 时逐条人工比对。
- Agent 再核对主语、否定、范围、单位、前后文和跨篇契约，尤其检查同一参数在不同页面或环境下的差异。发现明确冲突先修复再交付。脚本无法识别反义上下文或判断来源是否齐全。证据不足时提示缺口并交付可确认部分。
- 复核时只看知识库，尝试回答默认状态、一次变更与一次不触发条件、特殊参数、边界输入及最终结果，再对照原始证据。报告覆盖功能数、遗漏事实和无法核实的行为。复验结束清理临时记录。
