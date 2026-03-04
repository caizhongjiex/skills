#!/usr/bin/env python3
"""
禅道需求分析主入口脚本
"""

import sys
import os
import json
from fetch_zen_requirement import fetch_zen_requirement
from analyze_requirement import analyze_requirement
from generate_design_doc import generate_design_doc, save_design_doc

def main():
    """
    主函数
    """
    if len(sys.argv) != 2:
        print("Usage: python main.py <story_id>")
        print("  <story_id>: 禅道需求号")
        sys.exit(1)

    story_id = sys.argv[1]
    print(f"开始分析需求号 {story_id}...\n")

    # 获取需求信息
    print("1. 获取需求信息")
    requirement_info = fetch_zen_requirement(story_id)
    print(f"需求标题: {requirement_info['title']}")
    print(f"需求描述长度: {len(requirement_info['description'])} 字符")
    print("✅ 需求信息获取成功\n")

    # 分析需求
    print("2. 分析需求内容")
    analysis_result = analyze_requirement(requirement_info['title'], requirement_info['description'])
    print(f"图片数量: {analysis_result['images_count']}")
    print(f"业务关键词: {', '.join(analysis_result['title_keywords'] + analysis_result['desc_keywords'])}")
    if analysis_result['technical_keywords']:
        print(f"技术关键词: {', '.join(analysis_result['technical_keywords'])}")
    print("✅ 需求分析完成\n")

    # 生成设计文档
    print("3. 生成研发设计文档")
    design_doc = generate_design_doc(analysis_result)
    filename = save_design_doc(design_doc, story_id=story_id)
    print(f"✅ 研发设计文档已生成: {filename}\n")

    print("=== 需求分析与设计文档生成完成 ===")

if __name__ == "__main__":
    main()
