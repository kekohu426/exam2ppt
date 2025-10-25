#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试主题系统
"""

import sys
sys.path.append('backend')

from themes import list_themes, get_theme

print("="*60)
print("PPT主题系统测试")
print("="*60)

# 1. 列出所有主题
print("\n可用主题列表：")
print("-"*60)
themes = list_themes()
for theme in themes:
    default_marker = " [默认]" if theme['is_default'] else ""
    print(f"\n{theme['id']}{default_marker}")
    print(f"  名称: {theme['name']}")
    print(f"  描述: {theme['description']}")
    print(f"  配色预览: {', '.join(theme['preview_colors'])}")

# 2. 测试获取主题配置
print("\n\n" + "="*60)
print("测试获取主题配置")
print("="*60)

theme_name = "business_blue"
print(f"\n获取主题: {theme_name}")
theme_config = get_theme(theme_name)
print(f"  标题背景色: RGB{theme_config['colors']['title_bg']}")
print(f"  页面背景色: RGB{theme_config['colors']['page_background']}")
print(f"  装饰线颜色: RGB{theme_config['visual_enhancements']['accent_line']['color']}")

print("\n\n" + "="*60)
print("主题系统测试完成")
print("="*60)
