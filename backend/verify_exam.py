# -*- coding: utf-8 -*-
"""
试卷解析验证脚本
生成Markdown格式的解析报告，用于验证解析结果
"""

import sys
import json
from datetime import datetime
from models import db, init_db, Exam, Section, Question
from flask import Flask

def generate_exam_report(exam_id, output_file=None):
    """
    生成试卷解析报告

    参数:
        exam_id: 试卷ID
        output_file: 输出文件路径，None则输出到stdout
    """
    # 查询试卷
    exam = Exam.query.get(exam_id)
    if not exam:
        print(f"❌ 未找到试卷 ID={exam_id}")
        return False

    # 查询所有大题和题目
    sections = Section.query.filter_by(exam_id=exam_id).order_by(Section.order_index).all()

    # 开始生成报告
    lines = []
    lines.append(f"# 试卷解析报告")
    lines.append(f"")
    lines.append(f"**试卷标题：** {exam.title}")
    lines.append(f"**上传时间：** {exam.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**解析时间：** {exam.parsed_at.strftime('%Y-%m-%d %H:%M:%S') if exam.parsed_at else '未解析'}")
    lines.append(f"**状态：** {exam.status}")
    lines.append(f"")

    # 统计信息
    if exam.statistics:
        stats = json.loads(exam.statistics)
        lines.append(f"## 📊 统计信息")
        lines.append(f"")
        lines.append(f"- **大题数量：** {stats.get('section_count', 0)}")
        lines.append(f"- **题目数量：** {stats.get('question_count', 0)}")
        lines.append(f"- **有背景材料：** {'是' if stats.get('has_background') else '否'}")

        # 图表统计
        figure_map = stats.get('figure_map', {})
        table_count = sum(1 for v in figure_map.values() if v.get('kind') == '表')
        image_count = sum(1 for v in figure_map.values() if v.get('kind') == '图')
        lines.append(f"- **图片数量：** {image_count}")
        lines.append(f"- **表格数量：** {table_count}")
        lines.append(f"")

    # 大题和题目详情
    lines.append(f"## 📝 题目详情")
    lines.append(f"")

    total_questions = 0

    for section in sections:
        lines.append(f"### {section.section_number}、{section.section_title} ({section.section_score})")
        lines.append(f"")

        # 大题背景
        if section.background_text:
            lines.append(f"**【大题背景】**")
            lines.append(f"")
            lines.append(f"{section.background_text}")
            lines.append(f"")

        # 大题背景图表
        bg_images = json.loads(section.background_images) if section.background_images else []
        bg_tables = json.loads(section.background_tables) if section.background_tables else []
        if bg_images or bg_tables:
            lines.append(f"**【大题背景图表】**")
            for img in bg_images:
                lines.append(f"- 图片: `{img.split('/')[-1]}`")
            for tbl in bg_tables:
                lines.append(f"- 表格: `{tbl.split('/')[-1]}`")
            lines.append(f"")

        # 题目列表
        questions = Question.query.filter_by(section_id=section.id).order_by(Question.order_index).all()

        for q in questions:
            total_questions += 1

            # 题号和基本信息
            lines.append(f"#### 题 {q.question_id}")
            lines.append(f"")
            lines.append(f"- **题型：** {q.question_type}")
            lines.append(f"- **分值：** {q.score}")
            lines.append(f"")

            # 父题干（如果有）
            if q.parent_stem:
                lines.append(f"**【父题干】**")
                lines.append(f"")
                lines.append(f"{q.parent_stem}")
                lines.append(f"")

            # 共享背景（如果有）
            if q.scoped_background_text:
                lines.append(f"**【共享背景】**")
                lines.append(f"")
                lines.append(f"{q.scoped_background_text}")
                lines.append(f"")

                # 共享背景图表
                scoped_images = json.loads(q.scoped_background_images) if q.scoped_background_images else []
                if scoped_images:
                    lines.append(f"**【共享背景图表】**")
                    for img in scoped_images:
                        filename = img.split('/')[-1]
                        # 判断是图还是表
                        if 'table_' in filename:
                            lines.append(f"- 表格: `{filename}`")
                        else:
                            lines.append(f"- 图片: `{filename}`")
                    lines.append(f"")

            # 题干
            lines.append(f"**【题干】**")
            lines.append(f"")
            lines.append(f"{q.stem}")
            lines.append(f"")

            # 题目图表
            images = json.loads(q.images) if q.images else []
            tables = json.loads(q.tables) if q.tables else []
            if images or tables:
                lines.append(f"**【题目图表】**")
                for img in images:
                    lines.append(f"- 图片: `{img.split('/')[-1]}`")
                for tbl in tables:
                    lines.append(f"- 表格: `{tbl.split('/')[-1]}`")
                lines.append(f"")

            # 选项
            options = json.loads(q.options) if q.options else []
            if options:
                lines.append(f"**【选项】**")
                lines.append(f"")
                for opt in options:
                    lines.append(f"- {opt}")
                lines.append(f"")

            lines.append(f"---")
            lines.append(f"")

        lines.append(f"")

    # 汇总
    lines.append(f"## ✅ 验证汇总")
    lines.append(f"")
    lines.append(f"- 解析大题数: {len(sections)}")
    lines.append(f"- 解析题目数: {total_questions}")
    lines.append(f"- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"")

    # 输出
    report = '\n'.join(lines)

    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"✅ 报告已保存到: {output_file}")
    else:
        print(report)

    return True


def main():
    """命令行入口"""
    if len(sys.argv) < 2:
        print("用法: python verify_exam.py <exam_id> [output_file.md]")
        print("示例: python verify_exam.py 15")
        print("示例: python verify_exam.py 15 report.md")
        sys.exit(1)

    exam_id = int(sys.argv[1])
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    # 初始化Flask应用和数据库
    from config import SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = SQLALCHEMY_TRACK_MODIFICATIONS
    init_db(app)

    # 在应用上下文中运行
    with app.app_context():
        success = generate_exam_report(exam_id, output_file)
        sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
