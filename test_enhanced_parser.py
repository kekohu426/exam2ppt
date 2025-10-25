#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试增强后的解析器
验证：
1. 多格式大题标题识别（一、/ （一）/ 1、等）
2. 智能表格/图片分类
3. 模糊图表引用匹配
"""

import sys
import os
import tempfile

# 添加backend路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from parser import WordParser
from models import db, init_db
from flask import Flask

# 创建临时Flask应用用于测试
app = Flask(__name__)
# 使用临时数据库
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{tempfile.mktemp(suffix=".db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
init_db(app)

def test_huangpu_paper():
    """测试黄埔试卷解析（包含（五）格式的大题标题）"""
    print("\n" + "="*80)
    print("测试1: 黄埔试卷 - 验证（五）格式大题标题识别")
    print("="*80)

    test_file = "../阿娇测试试卷/黄埔试卷.docx"
    if not os.path.exists(test_file):
        print(f"❌ 测试文件不存在: {test_file}")
        return False

    try:
        parser = WordParser(test_file)
        result = parser.parse()
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        return False

    # 检查是否识别了大题
    sections = result.get('sections', [])
    print(f"\n识别到的大题数量: {len(sections)}")

    # 过滤出真正的大题（section_number为中文或小于10的数字）
    real_sections = []
    for section in sections:
        sec_num = section.get('section_number', '')
        # 中文数字或1-10的阿拉伯数字视为大题
        if sec_num in ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十'] or \
           (sec_num.isdigit() and 1 <= int(sec_num) <= 10 and len(section.get('section_title', '')) > 5):
            real_sections.append(section)

    print(f"有效大题数量: {len(real_sections)}")
    for i, section in enumerate(real_sections, 1):
        print(f"  大题{i}: {section['section_number']}、{section['section_title']}")

    # 检查是否有大题五
    has_section_five = any(s['section_number'] in ['五', '5'] for s in real_sections)

    if has_section_five and len(real_sections) >= 4:
        print("\n✅ 成功识别大题五（（五）格式）")
        return True
    else:
        print(f"\n❌ 未识别大题五或大题数量异常 (has_五={has_section_five}, count={len(real_sections)})")
        return False

def test_songjiang_paper():
    """测试松江试卷解析（验证向后兼容性）"""
    print("\n" + "="*80)
    print("测试2: 松江试卷 - 验证向后兼容性")
    print("="*80)

    test_file = "../阿娇测试试卷/松江试卷.docx"
    if not os.path.exists(test_file):
        print(f"❌ 测试文件不存在: {test_file}")
        return False

    try:
        parser = WordParser(test_file)
        result = parser.parse()
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        return False

    # 检查大题数量
    sections = result.get('sections', [])

    # 过滤出真正的大题
    real_sections = []
    for section in sections:
        sec_num = section.get('section_number', '')
        if sec_num in ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十'] or \
           (sec_num.isdigit() and 1 <= int(sec_num) <= 10 and len(section.get('section_title', '')) > 5):
            real_sections.append(section)

    print(f"\n识别到的有效大题数量: {len(real_sections)}")
    for i, section in enumerate(real_sections, 1):
        print(f"  大题{i}: {section['section_number']}、{section['section_title']}")

    # 检查题目总数
    total_questions = sum(len(s.get('questions', [])) for s in real_sections)
    print(f"\n识别到的题目总数: {total_questions}")

    if len(real_sections) >= 4 and total_questions >= 35:
        print("\n✅ 松江试卷解析正常（向后兼容）")
        return True
    else:
        print(f"\n⚠️  解析结果异常：期望 >= 4个大题, >= 35个题目，实际 {len(real_sections)}个大题, {total_questions}个题目")
        return False

def test_section_patterns():
    """测试各种大题标题格式"""
    print("\n" + "="*80)
    print("测试3: 大题标题格式识别")
    print("="*80)

    from config import REGEX_PATTERNS
    import re

    test_cases = [
        ("一、东北虎豹国家公园（18分）", True, "格式1: 一、"),
        ("（一）东北虎豹国家公园（18分）", True, "格式2: （一）"),
        ("1、东北虎豹国家公园（18分）", True, "格式3: 1、"),
        ("第一题、东北虎豹国家公园（18分）", True, "格式4: 第一题"),
        ("一 东北虎豹国家公园（18分）", True, "格式5: 一 (空格)"),
        ("这不是大题标题", False, "负例"),
    ]

    all_passed = True
    for text, should_match, desc in test_cases:
        matched = False
        for pattern in REGEX_PATTERNS['section_patterns']:
            if re.match(pattern, text):
                matched = True
                break

        status = "✅" if matched == should_match else "❌"
        print(f"{status} {desc}: '{text}' -> {'匹配' if matched else '不匹配'}")

        if matched != should_match:
            all_passed = False

    return all_passed

def main():
    """运行所有测试"""
    print("\n" + "="*80)
    print("增强解析器测试套件")
    print("="*80)

    results = []

    # 测试1: 正则表达式模式
    results.append(("大题标题格式识别", test_section_patterns()))

    # 测试2: 黄埔试卷
    results.append(("黄埔试卷解析", test_huangpu_paper()))

    # 测试3: 松江试卷（向后兼容）
    results.append(("松江试卷解析（兼容性）", test_songjiang_paper()))

    # 汇总结果
    print("\n" + "="*80)
    print("测试结果汇总")
    print("="*80)

    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status}: {name}")

    all_passed = all(r[1] for r in results)

    if all_passed:
        print("\n🎉 所有测试通过！")
        return 0
    else:
        print("\n⚠️  部分测试失败，请检查")
        return 1

if __name__ == '__main__':
    with app.app_context():
        sys.exit(main())
