#!/usr/bin/env python3
"""
获取禅道需求信息的脚本

获取所有章节内容（需求描述、研发详设、评审结果等），
并按优先级排序，方便后续分析时优先采用评审后的内容。
"""

import requests
from bs4 import BeautifulSoup
import base64
import os
import json

# 关键章节配置：(章节名称关键字, 优先级)
# 优先级数字越小越重要，P0=最高
SECTIONS_CONFIG = [
    (["评审结果", "评审意见", "评审结论"], "P0", "评审后的结论和修改建议，是对原始需求的权威修正"),
    (["研发详设", "详细设计", "技术方案"], "P1", "评审通过后的详细设计方案"),
    (["需求描述"], "P2", "原始需求描述"),
    (["验收标准", "测试要求", "验收要求"], "P3", "验收条件和测试要求"),
    (["备注", "其他说明", "补充说明"], "P3", "补充说明"),
]


def fetch_zen_requirement(story_id):
    """
    从禅道获取需求信息（所有章节）

    Args:
        story_id: 需求号

    Returns:
        dict: 包含需求标题和各章节内容的字典
              {
                  "title": "需求标题",
                  "sections": [
                      {"name": "评审结果", "priority": "P0", "description": "...", "html": "..."},
                      {"name": "需求描述", "priority": "P2", "description": "...", "html": "..."},
                  ],
                  "images": [{"section": "需求描述", "src": "filename.png", "path": "images/xxx.png"}]
              }
    """
    url = f"http://114.215.149.146:81/zentao/story-view-{story_id}.html"
    login_url = "http://114.215.149.146:81/zentao/user-login.html"
    username = "caizhongjie"
    password = "CZ19930110#$%"

    session = requests.Session()

    try:
        # 登录
        login_data = {
            "account": username,
            "password": password,
            "keepLogin[]": "on",
            "referer": "/zentao/my/"
        }
        login_response = session.post(login_url, data=login_data)
        login_response.raise_for_status()

        # 获取需求页面
        story_response = session.get(url)
        story_response.raise_for_status()

        soup = BeautifulSoup(story_response.text, 'html.parser')

        # 获取需求标题
        title_tag = soup.find('span', class_='text', title=True)
        title = title_tag.get('title').strip() if title_tag else '未找到标题'

        # 获取所有章节
        sections = _extract_sections(soup, session, story_id)

        # 按优先级排序（P0 在前）
        sections.sort(key=lambda s: _priority_order(s['priority']))

        return {
            "title": title,
            "sections": sections,
        }

    except requests.exceptions.RequestException as e:
        print(f"请求错误: {e}")
        return {
            "title": "获取失败",
            "sections": [{"name": "错误", "priority": "PX", "description": str(e), "html": ""}]
        }
    except Exception as e:
        print(f"解析错误: {e}")
        return {
            "title": "解析失败",
            "sections": [{"name": "错误", "priority": "PX", "description": str(e), "html": ""}]
        }


def _priority_order(priority):
    """优先级排序，数字越小越靠前"""
    if priority.startswith('P'):
        try:
            return int(priority[1:])
        except ValueError:
            return 99
    return 99


def _extract_sections(soup, session, story_id):
    """
    提取禅道页面中的所有关键章节

    禅道页面结构：
    <div class="detail-title">需求描述</div>
    <div class="detail-content">...</div>
    """
    sections = []
    images = []
    images_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
    os.makedirs(images_dir, exist_ok=True)

    # 查找所有 detail-title
    detail_titles = soup.find_all('div', class_='detail-title')

    # 如果上面的结构找不到，尝试备选结构
    if not detail_titles:
        detail_titles = soup.find_all(['h3', 'h4', 'dt'], class_=lambda c: c and ('title' in c.lower() or 'header' in c.lower()))

    matched_sections = set()

    for title_tag in detail_titles:
        title_text = title_tag.get_text(strip=True)

        # 匹配章节配置
        matched_config = None
        for keywords, priority, description in SECTIONS_CONFIG:
            for keyword in keywords:
                if keyword in title_text:
                    matched_config = (title_text, priority, description)
                    matched_sections.add(keyword)
                    break
            if matched_config:
                break

        if not matched_config:
            # 未匹配的章节，使用原始标题
            matched_config = (title_text, "P4", "其他章节")

        section_name, section_priority, section_description = matched_config

        # 获取对应的 content
        content_div = title_tag.find_next_sibling('div', class_='detail-content')

        # 备选：内容可能在同级的 div 或 td 中
        if not content_div:
            content_div = title_tag.find_next_sibling('div')
        if not content_div:
            next_elem = title_tag.find_next_sibling()
            if next_elem and next_elem.name in ('div', 'td', 'p'):
                content_div = next_elem

        if content_div:
            html_content = str(content_div)

            # 处理图片
            section_images = _download_images(content_div, session, section_name, images_dir)
            images.extend(section_images)

            sections.append({
                "name": section_name,
                "priority": section_priority,
                "description": section_description,
                "html": html_content,
                "images": section_images,
            })

    # 如果没找到任何章节，尝试备选方案：查找整个 detail-content
    if not sections:
        all_contents = soup.find_all('div', class_='detail-content')
        for i, content_div in enumerate(all_contents):
            html_content = str(content_div)
            section_images = _download_images(content_div, session, "需求描述", images_dir)
            images.extend(section_images)
            sections.append({
                "name": "需求描述" if i == 0 else f"补充内容{i}",
                "priority": "P2" if i == 0 else "P4",
                "description": "需求描述（备选方案提取）" if i == 0 else "补充内容",
                "html": html_content,
                "images": section_images,
            })

    return sections


def _download_images(content_div, session, section_name, images_dir):
    """下载章节中的图片并返回图片信息列表"""
    images = []
    img_tags = content_div.find_all('img')

    for img_tag in img_tags:
        img_src = img_tag.get('src')
        if img_src:
            img_url = f"http://114.215.149.146:81{img_src}" if img_src.startswith('/') else img_src
            img_filename = os.path.basename(img_src.split('?')[0])
            if not img_filename:
                img_filename = f"{section_name}_{len(images)}.png"
            img_path = os.path.join(images_dir, img_filename)

            try:
                img_response = session.get(img_url)
                if img_response.status_code == 200:
                    with open(img_path, 'wb') as f:
                        f.write(img_response.content)
                    images.append({
                        "section": section_name,
                        "src": img_url,
                        "path": img_path,
                        "filename": img_filename,
                    })
            except Exception as e:
                print(f"  下载图片失败: {img_url} - {e}")

    return images


def print_sections(sections):
    """格式化打印所有章节内容"""
    for section in sections:
        name = section['name']
        priority = section['priority']
        desc = section['description']
        html = section['html']

        print(f"\n=== 章节: [{name}] (优先级: {priority}) ===")
        print(f"说明: {desc}")

        # 解析HTML并打印纯文本
        soup = BeautifulSoup(html, 'html.parser')

        # 打印图片信息
        imgs = soup.find_all('img')
        if imgs:
            print(f"[包含 {len(imgs)} 张图片]")
            for img in imgs:
                src = img.get('src', '')
                print(f"  图片: {os.path.basename(src.split('?')[0])}")

        # 打印文本内容
        text = soup.get_text(strip=True)
        if text:
            print(f"内容:\n{text[:2000]}{'...' if len(text) > 2000 else ''}")
        else:
            print("（无文本内容）")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python fetch_zen_requirement.py <story_id>")
        sys.exit(1)

    story_id = sys.argv[1]
    result = fetch_zen_requirement(story_id)

    print(f"需求标题: {result['title']}")
    print(f"章节数量: {len(result['sections'])}")

    print_sections(result['sections'])
