#!/usr/bin/env python3
"""
研发设计文档生成脚本
"""

import datetime

def generate_design_doc(analysis_result):
    """
    生成研发设计文档

    Args:
        analysis_result: 需求分析结果

    Returns:
        str: 生成的文档内容
    """
    # 获取当前日期
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")

    # 构建文档内容
    doc_content = f"""# 研发设计文档

## 基本信息

| 项目 | 内容 |
|------|------|
| 文档名称 | {analysis_result['title']} 研发设计文档 |
| 需求标题 | {analysis_result['title']} |
| 作者 | AI 需求分析助手 |
| 版本 | 1.0 |
| 创建日期 | {current_date} |
| 最后更新 | {current_date} |

## 1. 需求概述

{analysis_result['title']}

## 2. 需求分析

### 2.1 功能需求

"""

    if analysis_result['functional_requirements']:
        for i, req in enumerate(analysis_result['functional_requirements'], 1):
            doc_content += f"{i}. {req}\n"
    else:
        doc_content += "暂无明确的功能需求描述"

    doc_content += """

### 2.2 非功能需求

"""

    if analysis_result['non_functional_requirements']:
        for i, req in enumerate(analysis_result['non_functional_requirements'], 1):
            doc_content += f"{i}. {req}\n"
    else:
        doc_content += "暂无明确的非功能需求描述"

    doc_content += """

### 2.3 需求描述

```
"""
    doc_content += analysis_result['text_content']
    doc_content += """
```

### 2.4 关键词分析

- **业务关键词**: {}\n""".format(', '.join(analysis_result['title_keywords'] + analysis_result['desc_keywords']))

    if analysis_result['technical_keywords']:
        doc_content += "- **技术关键词**: {}\n".format(', '.join(analysis_result['technical_keywords']))

    if analysis_result['images_count'] > 0:
        doc_content += f"- **图片数量**: {analysis_result['images_count']}\n"

    doc_content += """

## 3. 技术架构设计

### 3.1 系统架构

根据需求分析，系统应采用以下架构：

- **前端**: 使用现代化框架（如 React/Vue）
- **后端**: 采用微服务架构
- **数据库**: 使用关系型数据库（如 MySQL）和非关系型数据库（如 Redis）
- **部署**: 容器化部署（Docker + Kubernetes）

### 3.2 模块划分

基于需求分析，系统可分为以下模块：

"""

    # 基于关键词生成模块划分
    modules = []
    if '用户' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('用户管理模块')
    if '数据' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('数据管理模块')
    if '查询' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('查询模块')
    if '统计' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('统计分析模块')
    if '报表' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('报表模块')
    if '权限' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('权限管理模块')
    if '配置' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
        modules.append('系统配置模块')

    if modules:
        for i, module in enumerate(modules, 1):
            doc_content += f"{i}. {module}\n"
    else:
        doc_content += "1. 核心业务模块\n"
        doc_content += "2. 辅助功能模块\n"
        doc_content += "3. 基础服务模块\n"

    doc_content += """

## 4. 功能模块详细设计

### 4.1 核心功能设计

"""

    if analysis_result['functional_requirements']:
        for i, req in enumerate(analysis_result['functional_requirements'], 1):
            doc_content += f"### 4.1.{i} {req}\n\n"
            doc_content += "#### 4.1.{i}.1 功能描述\n"
            doc_content += f"{req}\n\n"
            doc_content += "#### 4.1.{i}.2 界面设计\n"
            doc_content += "TODO: 设计界面原型\n\n"
            doc_content += "#### 4.1.{i}.3 接口设计\n"
            doc_content += "TODO: 设计接口\n\n"
    else:
        doc_content += "TODO: 详细设计核心功能\n"

    doc_content += """

## 5. 数据库设计

### 5.1 数据模型设计

根据需求分析，系统可能需要以下数据模型：

"""

    if analysis_result['technical_keywords']:
        if '用户' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
            doc_content += "#### 5.1.1 用户表\n\n"
            doc_content += "| 字段名 | 类型 | 长度 | 必填 | 说明 |\n"
            doc_content += "|--------|------|------|------|------|\n"
            doc_content += "| id | bigint | 20 | 是 | 主键 |\n"
            doc_content += "| username | varchar | 50 | 是 | 用户名 |\n"
            doc_content += "| password | varchar | 100 | 是 | 密码 |\n"
            doc_content += "| email | varchar | 100 | 否 | 邮箱 |\n"
            doc_content += "| phone | varchar | 20 | 否 | 电话 |\n"
            doc_content += "| created_at | datetime | - | 是 | 创建时间 |\n"
            doc_content += "| updated_at | datetime | - | 是 | 更新时间 |\n\n"

        if '数据' in analysis_result['title_keywords'] + analysis_result['desc_keywords']:
            doc_content += "#### 5.1.2 业务数据表\n\n"
            doc_content += "| 字段名 | 类型 | 长度 | 必填 | 说明 |\n"
            doc_content += "|--------|------|------|------|------|\n"
            doc_content += "| id | bigint | 20 | 是 | 主键 |\n"
            doc_content += "| user_id | bigint | 20 | 是 | 用户ID |\n"
            doc_content += "| data | json | - | 否 | 业务数据 |\n"
            doc_content += "| created_at | datetime | - | 是 | 创建时间 |\n"
            doc_content += "| updated_at | datetime | - | 是 | 更新时间 |\n\n"
    else:
        doc_content += "TODO: 设计数据模型\n"

    doc_content += """

## 6. 接口设计

### 6.1 API 接口设计

TODO: 设计系统的 API 接口

## 7. 测试计划

### 7.1 测试策略

- **单元测试**: 覆盖核心功能模块
- **集成测试**: 测试模块间的交互
- **系统测试**: 测试整个系统的功能
- **性能测试**: 测试系统的响应时间和并发能力
- **安全测试**: 测试系统的安全性

### 7.2 测试用例

TODO: 设计详细的测试用例

## 8. 部署计划

### 8.1 部署架构

- 使用 Docker 容器化部署
- 使用 Kubernetes 进行容器编排
- 使用 CI/CD 自动化部署流程

### 8.2 环境准备

- 开发环境: 本地开发环境
- 测试环境: 测试服务器
- 预生产环境: 预生产服务器
- 生产环境: 生产服务器

## 9. 风险分析与应对

### 9.1 技术风险

- **风险1**: 技术选型不当
  - 应对措施: 进行充分的技术调研和评估
- **风险2**: 需求变更频繁
  - 应对措施: 建立灵活的需求变更管理机制
- **风险3**: 开发进度延期
  - 应对措施: 进行充分的开发计划和进度跟踪

### 9.2 业务风险

- **风险1**: 用户需求理解偏差
  - 应对措施: 加强与业务部门的沟通
- **风险2**: 系统上线失败
  - 应对措施: 进行充分的测试和上线准备

## 10. 附录

### 10.1 参考文献

- 需求文档: ZenTao 需求管理系统
- 技术文档: 相关技术文档

### 10.2 图表索引

TODO: 添加图表索引

### 10.3 术语表

TODO: 添加术语表
"""

    return doc_content

def save_design_doc(doc_content, filename=None, story_id=None):
    """
    保存设计文档到文件

    Args:
        doc_content: 文档内容
        filename: 文件名
        story_id: 需求号（用于命名）

    Returns:
        str: 保存的文件名
    """
    if filename is None:
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        if story_id:
            filename = f"研发设计文档_{story_id}_{timestamp}.md"
        else:
            filename = f"研发设计文档_{timestamp}.md"

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(doc_content)

    return filename

if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) != 2:
        print("Usage: python generate_design_doc.py <analysis_result.json>")
        sys.exit(1)

    result_file = sys.argv[1]

    try:
        with open(result_file, 'r', encoding='utf-8') as f:
            analysis_result = json.load(f)

        doc_content = generate_design_doc(analysis_result)
        filename = save_design_doc(doc_content)

        print(f"研发设计文档已生成: {filename}")
    except Exception as e:
        print(f"生成文档时出错: {e}")
        sys.exit(1)
