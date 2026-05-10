---
name: requirement-initial-review
description: 用禅道需求号做脚本化需求初评。只要用户给出需求号，要求结合禅道、Outline 知识库、GIS 或外勤代码仓库做可行性评审、产品判断、实现参考、工时评估，或要求回填禅道备注、对比人工最终结论并沉淀自我记忆时，都应使用。默认全程脚本优先，除非脚本报错否则不要人工干预。
---

# Requirement Initial Review

面向禅道需求初评的全局 skill。

## 使用范围

- 输入通常是禅道需求号，允许补充业务域提示 `gis` 或 `patrol`
- 评审必须结合：
  - 禅道需求原文和历史备注
  - Outline 知识库
  - 对应代码仓库
- 输出必须包含：
  - 产品判断
  - 实现参考
  - 风险与待确认项
  - 工时评估
  - 禅道备注草稿

## 工作方式

优先通过本目录下的脚本完成：

1. `scripts/run_review.py`
2. `scripts/writeback_remark.py`
3. `scripts/learning_engine.py`

只有在脚本明确报错时，才允许人工干预。

## 已验证登录链路

- 禅道：
  - 基础地址：`http://114.215.149.146:81/zentao`
  - 登录入口：`/user-login.html`
  - 需求详情：`/story-view-{story_id}.html`
  - 若环境变量缺失，优先复用本地已验证的禅道账号，不再重新摸索登录流程。
- Outline：
  - 基础地址：`http://192.168.10.38:13000`
  - OIDC 入口：`http://192.168.10.38:13000/auth/oidc`
  - 文档搜索接口：`/api/documents.search`
  - 若环境变量缺失，优先复用本地已验证的 Outline 账号；默认先走 `/auth/oidc` 获取登录态，再调用搜索接口。

## 固定规则

- 评审要以产品思维展开，但结论必须落到接口、模块、配置或代码证据。
- 禅道备注中必须带上这句声明：
  - `以下内容为 AI 自动分析结论，仅供参考，以最终人工评审为准。`
- 完整报告允许包含短代码片段；禅道备注只保留摘要级技术依据。
- 运行评审前先读取 `memory/review_patterns.md`，把历史纠偏点转化为“本次特别检查项”。
- GIS 需求里如果能识别出稳定功能名，例如“分类统计”“快速查询”“横切面纵剖面”“属性分析”“图上统计”，应先在 WebGIS 工程里检索前端菜单配置，再以菜单入口继续追踪路由、页面组件、接口与分析代码。
- 评审产物默认写入 `/Users/xiaoshi/Documents/code/AI/requirement-review`，方便统一归档和查看；若需临时改路径，优先通过环境变量 `REQUIREMENT_REVIEW_OUTPUT_DIR` 或参数 `--output-dir` 覆盖。

## 目录说明

- `scripts/`
  - 评审主入口、禅道客户端、Outline 客户端、仓库分析、报告生成、备注写回、学习引擎
- `memory/`
  - 自我记忆与稳定纠偏规则
- `references/`
  - 评审模板、历史模式、回退说明
- `evals/`
  - 真实评测样例

## 常用命令

```bash
python3 scripts/run_review.py --story-id 38251 --domain gis
python3 scripts/run_review.py --story-id 38232 --domain patrol --prepare-writeback
python3 scripts/writeback_remark.py --story-id 38232 --remark-file /Users/xiaoshi/Documents/code/AI/requirement-review/38232-remark.md
python3 scripts/learning_engine.py --story-id 38232
```
