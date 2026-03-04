#!/usr/bin/env python3
"""
需求内容分析脚本
"""

import re
from bs4 import BeautifulSoup

def analyze_requirement(title, description):
    """
    分析需求内容

    Args:
        title: 需求标题
        description: 需求描述（HTML格式）

    Returns:
        dict: 分析结果
    """
    # 解析HTML
    soup = BeautifulSoup(description, 'html.parser')

    # 提取纯文本
    text_content = soup.get_text()

    # 分析标题
    title_keywords = extract_keywords(title)

    # 分析需求描述
    desc_keywords = extract_keywords(text_content)

    # 提取功能需求
    functional_requirements = extract_functional_requirements(text_content)

    # 提取非功能需求
    non_functional_requirements = extract_non_functional_requirements(text_content)

    # 提取技术关键词
    technical_keywords = extract_technical_keywords(text_content)

    return {
        "title": title,
        "text_content": text_content,
        "title_keywords": title_keywords,
        "desc_keywords": desc_keywords,
        "functional_requirements": functional_requirements,
        "non_functional_requirements": non_functional_requirements,
        "technical_keywords": technical_keywords,
        "images_count": count_images(description)
    }

def extract_keywords(text):
    """
    提取关键词

    Args:
        text: 输入文本

    Returns:
        list: 关键词列表
    """
    # 简单的关键词提取，实际应用中可以使用更复杂的算法
    keywords = []

    # 常见的业务关键词
    business_keywords = [
        "用户", "系统", "功能", "模块", "界面", "数据", "流程", "管理",
        "查询", "统计", "报表", "导入", "导出", "权限", "角色", "审批",
        "记录", "日志", "配置", "设置", "参数", "规则", "引擎"
    ]

    for keyword in business_keywords:
        if keyword in text:
            keywords.append(keyword)

    return list(set(keywords))

def extract_functional_requirements(text):
    """
    提取功能需求

    Args:
        text: 输入文本

    Returns:
        list: 功能需求列表
    """
    requirements = []

    # 常见的功能需求模式
    patterns = [
        r"需要.*功能",
        r"应该.*功能",
        r"必须.*功能",
        r"能够.*功能",
        r"支持.*功能",
        r"提供.*功能",
        r"实现.*功能",
        r"添加.*功能"
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        requirements.extend(matches)

    return requirements

def extract_non_functional_requirements(text):
    """
    提取非功能需求

    Args:
        text: 输入文本

    Returns:
        list: 非功能需求列表
    """
    requirements = []

    # 常见的非功能需求模式
    patterns = [
        r"性能.*要求",
        r"响应.*时间",
        r"并发.*用户",
        r"吞吐量.*要求",
        r"安全性.*要求",
        r"可靠性.*要求",
        r"可扩展性.*要求",
        r"可维护性.*要求",
        r"兼容性.*要求",
        r"用户体验.*要求"
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        requirements.extend(matches)

    return requirements

def extract_technical_keywords(text):
    """
    提取技术关键词

    Args:
        text: 输入文本

    Returns:
        list: 技术关键词列表
    """
    keywords = []

    # 常见的技术关键词
    technical_keywords = [
        "前端", "后端", "数据库", "API", "接口", "算法", "架构",
        "组件", "服务", "微服务", "容器", "云", "部署", "监控",
        "日志", "缓存", "队列", "消息", "存储", "计算", "网络"
    ]

    for keyword in technical_keywords:
        if keyword in text:
            keywords.append(keyword)

    return list(set(keywords))

def count_images(description):
    """
    统计图片数量

    Args:
        description: 需求描述（HTML格式）

    Returns:
        int: 图片数量
    """
    soup = BeautifulSoup(description, 'html.parser')
    return len(soup.find_all('img'))

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python analyze_requirement.py <title> <description>")
        sys.exit(1)

    title = sys.argv[1]
    description = ' '.join(sys.argv[2:])

    result = analyze_requirement(title, description)

    print("=== 需求分析结果 ===")
    print(f"标题: {result['title']}")
    print(f"图片数量: {result['images_count']}")
    print(f"标题关键词: {', '.join(result['title_keywords'])}")
    print(f"描述关键词: {', '.join(result['desc_keywords'])}")
    print(f"技术关键词: {', '.join(result['technical_keywords'])}")

    if result['functional_requirements']:
        print("\n功能需求:")
        for req in result['functional_requirements']:
            print(f"  - {req}")

    if result['non_functional_requirements']:
        print("\n非功能需求:")
        for req in result['non_functional_requirements']:
            print(f"  - {req}")
