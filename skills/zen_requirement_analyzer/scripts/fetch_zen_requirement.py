#!/usr/bin/env python3
"""
获取禅道需求信息的脚本
"""

import requests
from bs4 import BeautifulSoup
import base64
import os

def fetch_zen_requirement(story_id):
    """
    从禅道获取需求信息

    Args:
        story_id: 需求号

    Returns:
        dict: 包含需求标题和描述的字典
    """
    # 禅道地址
    url = f"http://114.215.149.146:81/zentao/story-view-{story_id}.html"

    # 登录信息
    login_url = "http://114.215.149.146:81/zentao/user-login.html"
    username = "caizhongjie"
    password = "CZ19930110#$%"

    # 创建会话
    session = requests.Session()

    # 登录
    login_data = {
        "account": username,
        "password": password,
        "keepLogin[]": "on",
        "referer": "/zentao/my/"
    }

    try:
        # 发送登录请求
        login_response = session.post(login_url, data=login_data)
        login_response.raise_for_status()

        # 获取需求页面
        story_response = session.get(url)
        story_response.raise_for_status()

        # 解析页面
        soup = BeautifulSoup(story_response.text, 'html.parser')

        # 获取需求标题
        title_tag = soup.find('span', class_='text', title=True)
        title = title_tag.get('title').strip() if title_tag else '未找到标题'

        # 获取需求描述
        description = ""

        # 查找需求描述部分
        desc_section = None

        # 查找包含"需求描述"的标题 - 精确查找
        detail_titles = soup.find_all('div', class_='detail-title')
        for tag in detail_titles:
            if tag.text.strip() == "需求描述":
                desc_section = tag
                break

        if desc_section:
            # 获取需求描述内容
            # 在禅道中，需求描述通常在 detail-title 后的 detail-content div 中
            detail_content = desc_section.find_next_sibling('div', class_='detail-content')

            if detail_content:
                # 获取所有内容
                description = str(detail_content)

                # 处理图片
                img_tags = detail_content.find_all('img')
                for img_tag in img_tags:
                    img_src = img_tag.get('src')
                    if img_src:
                        # 下载图片
                        img_url = f"http://114.215.149.146:81{img_src}" if img_src.startswith('/') else img_src
                        img_name = os.path.basename(img_src.split('?')[0])
                        img_path = os.path.join("images", img_name)

                        # 确保images目录存在
                        os.makedirs("images", exist_ok=True)

                        # 下载图片
                        img_response = session.get(img_url)
                        if img_response.status_code == 200:
                            with open(img_path, 'wb') as f:
                                f.write(img_response.content)

        return {
            "title": title,
            "description": description
        }

    except requests.exceptions.RequestException as e:
        print(f"请求错误: {e}")
        return {
            "title": "获取失败",
            "description": f"请求错误: {e}"
        }
    except Exception as e:
        print(f"解析错误: {e}")
        return {
            "title": "解析失败",
            "description": f"解析错误: {e}"
        }

if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python fetch_zen_requirement.py <story_id>")
        sys.exit(1)

    story_id = sys.argv[1]
    result = fetch_zen_requirement(story_id)

    print("需求标题:")
    print(result["title"])
    print("\n需求描述:")
    print(result["description"])
