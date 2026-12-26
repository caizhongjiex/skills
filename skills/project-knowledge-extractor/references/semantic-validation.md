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

- 优先用 `### 场景 F01 功能名`。优先读取显式场景标识，然后检查标题、元信息和入口与配置小节的功能编号。数字场景可按 04 菜单名、路由或配置键精确匹配，歧义时保留 S 加场景号并提示。支持原 `#### F01 功能名`。在任一场景内用 `##### 子功能 F01.01 名称` 独立登记，子功能沿用根菜单，兄弟短句互不替代。重复入口使用独立 S 编号并注明共享功能。L1 要求 behavior，L2 再加 interaction，L3 再加 initialization。traits 列出实际涉及的 interaction、calculation、special、permission、lifecycle，每项都要有同名非空短句数组。还支持 metric、chart、map、table、form、visual、data_model、api_contract、state、configuration、component。可在每条记录增加 `"contracts":{"/example/query":["value","percent"]}`，核对本节及 03 路径、所属表格行或接口小节中的响应字段。仅匹配静态文本，须再核实服务归属及条件。其他事实放入 other 组。简单功能用一段正文即可。
- 合并和润色后执行 `python3 -B scripts/audit_knowledge.py "<candidate_dir>" --project-root "<project_root>" --facts-file "<temp_json>" --format json`。可同时传 --state-file。正式目录复验用同一份清单。纯结构检查可省略 --facts-file。局部更新须报告未复核范围。
- 脚本检查编号和分级必填项，逐条在所属章节的单行正文中匹配连续短句，忽略反引号、标题、注释和围栏示例。缺项或改写仅提示。按编号、组名、序号回查源码，保留准确表述。只有证据或原记录确有变化才修订清单。无 Python 时逐条人工比对。
- Agent 再核对主语、否定、范围、单位、前后文和跨篇契约，尤其检查同一参数在不同页面或环境下的差异。发现明确冲突先修复再交付。脚本无法识别反义上下文或判断来源是否齐全。证据不足时提示缺口并交付可确认部分。
- 复核时只看知识库，尝试回答默认状态、一次变更与一次不触发条件、特殊参数、边界输入及最终结果，再对照原始证据。报告覆盖功能数、遗漏事实和无法核实的行为。复验结束清理临时记录。

多个入口共用功能编号时，在数字场景标题下单独写一行 `**场景标识** S53`，让复核记录随入口保持稳定。

## 可运行的事实清单示例

写作前在交付目录外保存 facts.json，固定原始预期和工程相对路径。来源变化时记录修订原因。以下为模拟示例，01 对应 `### 场景 FEAT-WW-01 外水调查` 和 `##### 子功能 FEAT-WW-01.01 分页`。父场景自身也应登记。

```json
{
  "features": {
    "FEAT-WW-01": {
      "level": "L1", "traits": [],
      "facts": {"behavior": ["查看调查结果"]},
      "evidence": [{"type":"source","path":"src/Outer.tsx","symbol":"Outer"}]
    },
    "FEAT-WW-01.01": {
      "level": "L3",
      "traits": ["state","api_contract"],
      "facts": {
        "behavior": ["浏览调查明细"],
        "initialization": ["默认第一页"],
        "interaction": ["翻页请求 /outer"],
        "state": ["失败保留原页"],
        "api_contract": ["分页器读取 data.total"]
      },
      "contracts": {"GET /outer":{"request":["page"],"response":["data.total"]}},
      "evidence": [{"type":"source","path":"src/Outer.tsx","line":42}]
    }
  }
}
```

旧版字段数组按响应字段处理。请求参数迁移到 request。方法写在路径前，JSON 数组用 data.items.id 表达字段层级。未标方向的普通字段表按响应处理，复杂情况人工核查。

## 解读 feature_coverage

- indexed_in_design / indexed 表示 04 编号在 01 主场景中出现的数量与清单总量。split_parents / main_sections 表示有子功能的主场景数与主场景总数。
- linked_contracts / contracts 和 matched_fields / fields 只统计清单登记的路径与字段。对照扫描发现的未登记调用，另列动态地址、未知分支与漏项。
- evidence_records 仅统计有来源定位的记录，interaction_records 统计登记交互的记录。逐条查看 notices 和源文件确认真实性。分母为零时写未评估。
- 独立还原另报任务数、可判定数、正确数及失败案例，不能从 matched_ids 换算。

涉及多选项控件时，按[选项与业务分支抽取](option-branch-extraction.md)逐项核对，保留选项与参数、联动组件及画面的对应关系。
