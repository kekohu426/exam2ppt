# -*- coding: utf-8 -*-
"""
调试API
提供解析过程的详细信息，用于可视化调试界面
"""

from flask import Blueprint, request, jsonify
from models import db, Exam, Section, Question
from parser import WordParser
from docx import Document
import os
import re

debug_bp = Blueprint('debug', __name__, url_prefix='/api/debug')


@debug_bp.route('/parse/<int:exam_id>', methods=['GET'])
def get_parse_details(exam_id):
    """
    获取试卷解析的详细信息
    返回段落级别的识别结果，用于调试界面展示
    """
    try:
        # 查询试卷
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'error': '试卷不存在'}), 404

        # 检查源文件是否存在
        if not os.path.exists(exam.file_path):
            return jsonify({'success': False, 'error': '源文件不存在'}), 404

        # 重新解析文档，获取详细信息
        parser = WordParser(exam.file_path)
        doc = Document(exam.file_path)

        # 分析每个段落
        paragraphs_detail = []
        for i, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if not text:
                continue

            # 识别段落类型
            para_type, parsed_content = parser._identify_paragraph_type(text)

            # 提取图片
            images = parser._extract_images_from_paragraph(para)

            # 构建段落详情
            para_detail = {
                'index': i,
                'text': text,
                'type': para_type,
                'images': [os.path.basename(img) for img in images] if images else [],
                'parsed_content': parsed_content if para_type != 'other' else None,
                'style': para.style.name if para.style else 'Normal'
            }

            # 根据段落类型添加额外信息
            if para_type == 'section':
                para_detail['section_info'] = {
                    'number': parsed_content.get('number', ''),
                    'title': parsed_content.get('title', ''),
                    'score': parsed_content.get('score', '')
                }
            elif para_type in ['question_level1', 'question_level2']:
                para_detail['question_info'] = {
                    'id': parsed_content.get('id', ''),
                    'stem': parsed_content.get('stem', ''),
                    'score': parsed_content.get('score', ''),
                    'type': parsed_content.get('type', '')
                }

            paragraphs_detail.append(para_detail)

        # 获取图表池信息
        parser.parse()  # 执行完整解析以获取图表池
        figure_pool = {
            key: os.path.basename(path)
            for key, path in parser.figure_pool.items()
        }

        # 获取最终解析结果
        sections = Section.query.filter_by(exam_id=exam_id).all()
        final_result = {
            'sections': [
                {
                    'id': s.id,
                    'number': s.section_number,
                    'title': s.section_title,
                    'question_count': len(s.questions)
                }
                for s in sections
            ]
        }

        return jsonify({
            'success': True,
            'exam': {
                'id': exam.id,
                'title': exam.title,
                'file_path': exam.file_path
            },
            'paragraphs': paragraphs_detail,
            'figure_pool': figure_pool,
            'final_result': final_result,
            'statistics': {
                'total_paragraphs': len(paragraphs_detail),
                'sections': len([p for p in paragraphs_detail if p['type'] == 'section']),
                'questions': len([p for p in paragraphs_detail if 'question' in p['type']]),
                'images': sum(len(p['images']) for p in paragraphs_detail)
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@debug_bp.route('/diagnose/<int:exam_id>', methods=['GET'])
def diagnose_issues(exam_id):
    """
    诊断解析中的潜在问题
    返回可能的错误和修正建议
    """
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'error': '试卷不存在'}), 404

        issues = []

        # 问题1: 检查是否有题号不连续
        sections = Section.query.filter_by(exam_id=exam_id).order_by(Section.id).all()
        for section in sections:
            questions = Question.query.filter_by(section_id=section.id).order_by(Question.question_id).all()
            question_ids = [int(q.question_id) for q in questions if q.question_id.isdigit()]

            if question_ids:
                for i in range(len(question_ids) - 1):
                    if question_ids[i+1] - question_ids[i] > 1:
                        issues.append({
                            'type': 'discontinuous_question_numbers',
                            'severity': 'warning',
                            'section': section.section_title,
                            'message': f'题号不连续：题{question_ids[i]}后直接是题{question_ids[i+1]}',
                            'suggestion': '可能有题目未被识别，请检查段落识别结果'
                        })

        # 问题2: 检查是否有题目没有图表但题干中提到了图表
        all_questions = Question.query.filter(
            Question.section_id.in_([s.id for s in sections])
        ).all()

        for q in all_questions:
            stem = q.stem or ''
            # 检查是否提到了图/表
            if re.search(r'[图表]\s*\d+', stem):
                has_images = q.images and len(eval(q.images)) > 0
                has_scoped_images = q.scoped_background_images and len(eval(q.scoped_background_images)) > 0

                if not has_images and not has_scoped_images:
                    issues.append({
                        'type': 'missing_figure',
                        'severity': 'error',
                        'question_id': q.question_id,
                        'section': q.section.section_title,
                        'message': f'题{q.question_id}题干中提到图表，但未分配图表',
                        'suggestion': '检查图表归属规则，或手动分配图表'
                    })

        # 问题3: 检查是否有大题标题被误识别为题目
        for section in sections:
            # 如果section_number是数字且大于20，可能是题号被误识别为大题
            if section.section_number.isdigit() and int(section.section_number) > 20:
                issues.append({
                    'type': 'section_misidentified',
                    'severity': 'error',
                    'section': section.section_title,
                    'message': f'大题编号"{section.section_number}"可能是题号被误识别',
                    'suggestion': '检查大题标题正则表达式，可能需要调整'
                })

        # 问题4: 检查是否有大题没有题目
        for section in sections:
            if len(section.questions) == 0:
                issues.append({
                    'type': 'empty_section',
                    'severity': 'warning',
                    'section': section.section_title,
                    'message': f'大题"{section.section_title}"没有题目',
                    'suggestion': '可能是题目识别失败，或该大题仅包含说明性文字'
                })

        return jsonify({
            'success': True,
            'issues': issues,
            'total_issues': len(issues),
            'error_count': len([i for i in issues if i['severity'] == 'error']),
            'warning_count': len([i for i in issues if i['severity'] == 'warning'])
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@debug_bp.route('/paragraph/<int:exam_id>/<int:para_index>', methods=['GET'])
def get_paragraph_detail(exam_id, para_index):
    """
    获取单个段落的详细信息
    用于点击段落时显示详情
    """
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'error': '试卷不存在'}), 404

        doc = Document(exam.file_path)
        paragraphs = [p for p in doc.paragraphs if p.text.strip()]

        if para_index >= len(paragraphs):
            return jsonify({'success': False, 'error': '段落索引超出范围'}), 404

        para = paragraphs[para_index]
        text = para.text.strip()

        parser = WordParser(exam.file_path)
        para_type, parsed_content = parser._identify_paragraph_type(text)
        images = parser._extract_images_from_paragraph(para)

        # 获取段落格式信息
        runs_info = []
        for run in para.runs:
            runs_info.append({
                'text': run.text,
                'bold': run.bold,
                'italic': run.italic,
                'underline': run.underline,
                'font_name': run.font.name if run.font else None,
                'font_size': run.font.size.pt if run.font and run.font.size else None
            })

        return jsonify({
            'success': True,
            'paragraph': {
                'index': para_index,
                'text': text,
                'type': para_type,
                'parsed_content': parsed_content,
                'style': para.style.name if para.style else 'Normal',
                'images': [os.path.basename(img) for img in images],
                'runs': runs_info,
                'alignment': str(para.alignment) if para.alignment else None
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
