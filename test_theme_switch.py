#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试主题切换功能 - 生成不同主题的PPT
"""

import sys
sys.path.append('backend')

from generator import PPTGenerator
import os

# 创建简单的测试数据
test_data = {
    'exam_info': {
        'title': '主题测试试卷',
        'exam_time': '2024年'
    },
    'sections': [
        {
            'section_number': '一',
            'section_title': '测试大题',
            'background_text': '这是背景文字，用于测试字体颜色和层次感。',
            'background_images': ['/Users/keko/Downloads/word2ppt10月6日/word2ppt_system/uploads/parsed_images/img_25c9097d96694565863554da01df0c24_5.png'],
            'questions': [
                {
                    'id': 1,
                    'question_id': 1,
                    'section_id': 1,
                    'order_index': 1,
                    'parent_stem': None,
                    'stem': '这是第1题，测试题干的字体大小和颜色',
                    'score': 5,
                    'question_type': '单选',
                    'options': ['A.选项A测试', 'B.选项B测试', 'C.选项C测试', 'D.选项D测试'],
                    'images': [],
                    'tables': [],
                    'scoped_background_text': '',
                    'scoped_background_images': []
                }
            ]
        }
    ]
}

# 测试所有主题
themes = [
    ('elegant_orange', '优雅橙'),
    ('business_blue', '商务蓝'),
    ('modern_purple', '现代紫'),
    ('fresh_green', '清新绿'),
    ('classic_red', '经典红')
]

print("="*60)
print("开始测试主题切换功能")
print("="*60)

for theme_id, theme_name in themes:
    print(f"\n正在生成 {theme_name} 主题PPT...")

    try:
        # 使用指定主题创建生成器
        generator = PPTGenerator(test_data, theme=theme_id)

        # 生成PPT
        output_path = f'/Users/keko/Downloads/word2ppt10月6日/test_theme_{theme_id}.pptx'
        result = generator.generate(output_path)

        if result['success']:
            file_size_kb = result['file_size'] / 1024
            print(f"  ✅ 成功: {output_path}")
            print(f"     页数: {result['slide_count']}, 大小: {file_size_kb:.1f}KB")
        else:
            print(f"  ❌ 失败: {result.get('error', '未知错误')}")
    except Exception as e:
        print(f"  ❌ 异常: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "="*60)
print("主题切换测试完成")
print("="*60)
print("\n请打开生成的PPT文件查看不同主题的效果：")
print("  - test_theme_elegant_orange.pptx")
print("  - test_theme_business_blue.pptx")
print("  - test_theme_modern_purple.pptx")
print("  - test_theme_fresh_green.pptx")
print("  - test_theme_classic_red.pptx")
