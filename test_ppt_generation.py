#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PPT生成功能完整测试
测试两列布局、图片侧边栏、默认占位图等功能
"""

import sys
import os

# 添加backend到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from generator import PPTGenerator
from pptx import Presentation
import json

def create_test_data():
    """创建测试数据"""
    return {
        'title': '测试试卷-两列布局验证',
        'sections': [
            {
                'section_number': '一',
                'section_title': '有图表的题目组',
                'background_text': '这是大题背景文本，用于测试背景文字在右侧列的显示效果。文字应该在右侧列清晰显示，图表应该在左侧边栏。',
                'background_images': [
                    '/Users/keko/Downloads/word2ppt10月6日/word2ppt_system/uploads/parsed_images/img_25c9097d96694565863554da01df0c24_5.png'
                ],
                'questions': [
                    {
                        'question_id': 1,
                        'stem': '这是第1题，测试有背景图片时的两列布局',
                        'content': '这是第1题，测试有背景图片时的两列布局',
                        'score': '2分',
                        'question_type': '单选',
                        'options': [
                            'A.选项A测试文字长度和换行效果',
                            'B.选项B测试文字长度和换行效果',
                            'C.选项C测试文字长度和换行效果',
                            'D.选项D测试文字长度和换行效果'
                        ],
                        'images': [],
                        'tables': [],
                        'scoped_background_text': '',
                        'scoped_background_images': []
                    },
                    {
                        'question_id': 2,
                        'stem': '这是第2题，测试有多张背景图片时的布局',
                        'content': '这是第2题，测试有多张背景图片时的布局',
                        'score': '3分',
                        'question_type': '多选',
                        'options': [
                            'A.选项A',
                            'B.选项B',
                            'C.选项C',
                            'D.选项D',
                            'E.选项E'
                        ],
                        'images': [],
                        'tables': [],
                        'scoped_background_text': '',
                        'scoped_background_images': []
                    }
                ]
            },
            {
                'section_number': '二',
                'section_title': '无图表的题目组',
                'background_text': '这是没有图表的大题背景文本，测试默认占位图的显示效果。左侧应该显示渐变色装饰图。',
                'background_images': [],
                'questions': [
                    {
                        'question_id': 3,
                        'stem': '这是第3题，测试无背景图片时的默认占位图',
                        'content': '这是第3题，测试无背景图片时的默认占位图',
                        'score': '2分',
                        'question_type': '单选',
                        'options': [
                            'A.选项A',
                            'B.选项B',
                            'C.选项C',
                            'D.选项D'
                        ],
                        'images': [],
                        'tables': [],
                        'scoped_background_text': '',
                        'scoped_background_images': []
                    }
                ]
            }
        ]
    }

def test_ppt_generation():
    """测试PPT生成"""
    print("="*80)
    print("开始测试PPT生成功能")
    print("="*80)

    # 1. 创建测试数据
    print("\n✓ 创建测试数据...")
    test_data = create_test_data()
    print(f"  - 大题数: {len(test_data['sections'])}")
    print(f"  - 总题目数: {sum(len(s['questions']) for s in test_data['sections'])}")

    # 2. 初始化生成器
    print("\n✓ 初始化PPT生成器...")
    generator = PPTGenerator(test_data)

    # 3. 生成PPT
    output_path = '/Users/keko/Downloads/word2ppt10月6日/test_output.pptx'
    print(f"\n✓ 生成PPT到: {output_path}")

    try:
        result = generator.generate(output_path)
        print(f"\n生成结果:")
        print(f"  - 成功: {result['success']}")
        print(f"  - 页数: {result['slide_count']}")
        print(f"  - 文件大小: {result['file_size']} bytes")

        # 4. 检查PPT结构
        print("\n✓ 检查PPT结构...")
        prs = Presentation(output_path)

        print(f"  - 幻灯片总数: {len(prs.slides)}")
        print(f"  - PPT尺寸: {prs.slide_width.cm:.2f}cm x {prs.slide_height.cm:.2f}cm")

        # 5. 逐页检查
        print("\n✓ 逐页检查...")
        for idx, slide in enumerate(prs.slides, 1):
            print(f"\n  第{idx}页:")
            print(f"    - 形状数量: {len(slide.shapes)}")

            # 统计形状类型
            textboxes = 0
            pictures = 0
            shapes = 0

            for shape in slide.shapes:
                if shape.shape_type == 14:  # Picture
                    pictures += 1
                    print(f"      [图片] 位置: ({shape.left.cm:.2f}, {shape.top.cm:.2f}), "
                          f"尺寸: {shape.width.cm:.2f}x{shape.height.cm:.2f}cm")
                elif shape.shape_type == 17:  # TextBox
                    textboxes += 1
                    if hasattr(shape, 'text'):
                        text_preview = shape.text[:50] if shape.text else "(空)"
                        print(f"      [文本框] {text_preview}")
                elif shape.shape_type == 1:  # Rectangle (可能是占位图)
                    shapes += 1
                    print(f"      [矩形/占位图] 位置: ({shape.left.cm:.2f}, {shape.top.cm:.2f}), "
                          f"尺寸: {shape.width.cm:.2f}x{shape.height.cm:.2f}cm")

            print(f"    统计: 图片{pictures}个, 文本框{textboxes}个, 其他形状{shapes}个")

        # 6. 检查是否有两列布局特征
        print("\n✓ 检查两列布局特征...")
        first_slide = prs.slides[0]

        # 检查是否有左侧图片/占位图(约在左边35%位置)
        left_elements = [s for s in first_slide.shapes if s.left.cm < 10]
        # 检查是否有右侧文字(约在右边62%位置)
        right_elements = [s for s in first_slide.shapes if s.left.cm > 10]

        print(f"  - 左侧元素(< 10cm): {len(left_elements)}个")
        print(f"  - 右侧元素(> 10cm): {len(right_elements)}个")

        if len(left_elements) > 0 and len(right_elements) > 0:
            print("  ✅ 两列布局特征明显")
        else:
            print("  ⚠️ 可能未使用两列布局")

        # 7. 检查默认占位图
        print("\n✓ 检查默认占位图(第3页应该有)...")
        if len(prs.slides) >= 3:
            slide3 = prs.slides[2]
            rectangles = [s for s in slide3.shapes if s.shape_type == 1]
            if rectangles:
                print(f"  ✅ 找到{len(rectangles)}个矩形形状(可能是占位图)")
                for rect in rectangles:
                    print(f"    位置: ({rect.left.cm:.2f}, {rect.top.cm:.2f}), "
                          f"尺寸: {rect.width.cm:.2f}x{rect.height.cm:.2f}cm")
            else:
                print("  ⚠️ 未找到矩形占位图")

        print("\n" + "="*80)
        print(f"✅ 测试完成！PPT已生成: {output_path}")
        print("="*80)
        print("\n请手动打开PPT检查:")
        print(f"  open {output_path}")

        return True

    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    test_ppt_generation()
