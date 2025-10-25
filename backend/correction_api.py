# -*- coding: utf-8 -*-
"""
修正API
处理用户对解析结果的手动修正操作
支持：合并/拆分大题和题目、重新分配图表、修改题号等
"""

from flask import Blueprint, request, jsonify
from models import db, Exam, Section, Question, CorrectionRecord
import json
from datetime import datetime

correction_bp = Blueprint('correction', __name__, url_prefix='/api/correction')


@correction_bp.route('/merge-sections', methods=['POST'])
def merge_sections():
    """
    合并多个大题为一个大题
    请求体：
    {
        "exam_id": 1,
        "section_ids": [2, 3],  # 要合并的大题ID列表
        "new_title": "合并后的标题",
        "new_number": "一"
    }
    """
    try:
        data = request.json
        exam_id = data.get('exam_id')
        section_ids = data.get('section_ids', [])
        new_title = data.get('new_title', '')
        new_number = data.get('new_number', '')

        if len(section_ids) < 2:
            return jsonify({'success': False, 'error': '至少需要选择2个大题进行合并'}), 400

        # 查询所有要合并的大题
        sections = Section.query.filter(Section.id.in_(section_ids)).all()
        if len(sections) != len(section_ids):
            return jsonify({'success': False, 'error': '部分大题不存在'}), 404

        # 记录原始数据
        original_data = {
            'sections': [{'id': s.id, 'number': s.section_number, 'title': s.section_title} for s in sections]
        }

        # 保留第一个大题，合并其他大题的题目到第一个
        target_section = sections[0]
        target_section.section_title = new_title
        target_section.section_number = new_number

        # 将其他大题的题目转移到第一个大题
        for section in sections[1:]:
            questions = Question.query.filter_by(section_id=section.id).all()
            for q in questions:
                q.section_id = target_section.id

            # 删除空大题
            db.session.delete(section)

        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=exam_id,
            correction_type='merge_sections',
            original_data=json.dumps(original_data, ensure_ascii=False),
            corrected_data=json.dumps({
                'merged_section_id': target_section.id,
                'new_title': new_title,
                'new_number': new_number
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'成功合并{len(section_ids)}个大题',
            'section_id': target_section.id
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/split-section', methods=['POST'])
def split_section():
    """
    将一个大题拆分为多个大题
    请求体：
    {
        "section_id": 2,
        "split_points": [  # 拆分点，指定哪些题目归入新大题
            {
                "question_ids": [5, 6, 7],
                "new_title": "新大题标题",
                "new_number": "二"
            }
        ]
    }
    """
    try:
        data = request.json
        section_id = data.get('section_id')
        split_points = data.get('split_points', [])

        section = Section.query.get(section_id)
        if not section:
            return jsonify({'success': False, 'error': '大题不存在'}), 404

        # 记录原始数据
        original_data = {
            'section_id': section.id,
            'title': section.section_title,
            'question_ids': [q.id for q in section.questions]
        }

        new_sections = []

        # 为每个拆分点创建新大题
        for split_point in split_points:
            question_ids = split_point.get('question_ids', [])
            new_title = split_point.get('new_title', '')
            new_number = split_point.get('new_number', '')

            # 创建新大题
            new_section = Section(
                exam_id=section.exam_id,
                section_number=new_number,
                section_title=new_title,
                section_background_text=section.section_background_text,
                section_background_images=section.section_background_images
            )
            db.session.add(new_section)
            db.session.flush()  # 获取新大题的ID

            # 将指定题目转移到新大题
            questions = Question.query.filter(Question.id.in_(question_ids)).all()
            for q in questions:
                q.section_id = new_section.id

            new_sections.append({
                'id': new_section.id,
                'title': new_title,
                'number': new_number,
                'question_count': len(questions)
            })

        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=section.exam_id,
            correction_type='split_section',
            original_data=json.dumps(original_data, ensure_ascii=False),
            corrected_data=json.dumps({
                'original_section_id': section_id,
                'new_sections': new_sections
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'成功拆分为{len(new_sections)}个新大题',
            'new_sections': new_sections
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/merge-questions', methods=['POST'])
def merge_questions():
    """
    合并多个题目为一个题目
    请求体：
    {
        "question_ids": [10, 11],
        "merged_stem": "合并后的题干"
    }
    """
    try:
        data = request.json
        question_ids = data.get('question_ids', [])
        merged_stem = data.get('merged_stem', '')

        if len(question_ids) < 2:
            return jsonify({'success': False, 'error': '至少需要选择2个题目进行合并'}), 400

        questions = Question.query.filter(Question.id.in_(question_ids)).all()
        if len(questions) != len(question_ids):
            return jsonify({'success': False, 'error': '部分题目不存在'}), 404

        # 记录原始数据
        original_data = {
            'questions': [{'id': q.id, 'stem': q.stem, 'question_id': q.question_id} for q in questions]
        }

        # 保留第一个题目，合并其他题目的内容
        target_question = questions[0]
        target_question.stem = merged_stem

        # 合并图片
        all_images = []
        for q in questions:
            if q.images:
                all_images.extend(eval(q.images))
        target_question.images = json.dumps(list(set(all_images)), ensure_ascii=False)

        # 删除其他题目
        for q in questions[1:]:
            db.session.delete(q)

        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=target_question.section.exam_id,
            correction_type='merge_questions',
            original_data=json.dumps(original_data, ensure_ascii=False),
            corrected_data=json.dumps({
                'merged_question_id': target_question.id,
                'merged_stem': merged_stem
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'成功合并{len(question_ids)}个题目',
            'question_id': target_question.id
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/split-question', methods=['POST'])
def split_question():
    """
    将一个题目拆分为多个题目
    请求体：
    {
        "question_id": 10,
        "new_questions": [
            {
                "question_id": "10",
                "stem": "第一部分题干",
                "images": []
            },
            {
                "question_id": "11",
                "stem": "第二部分题干",
                "images": []
            }
        ]
    }
    """
    try:
        data = request.json
        question_id = data.get('question_id')
        new_questions_data = data.get('new_questions', [])

        question = Question.query.get(question_id)
        if not question:
            return jsonify({'success': False, 'error': '题目不存在'}), 404

        # 记录原始数据
        original_data = {
            'question_id': question.id,
            'stem': question.stem,
            'images': question.images
        }

        # 更新第一个题目
        if new_questions_data:
            first_q = new_questions_data[0]
            question.question_id = first_q.get('question_id', question.question_id)
            question.stem = first_q.get('stem', '')
            question.images = json.dumps(first_q.get('images', []), ensure_ascii=False)

        # 创建新题目
        new_questions = []
        for i, q_data in enumerate(new_questions_data[1:], 1):
            new_q = Question(
                section_id=question.section_id,
                question_id=q_data.get('question_id', ''),
                stem=q_data.get('stem', ''),
                images=json.dumps(q_data.get('images', []), ensure_ascii=False),
                scoped_background_text=question.scoped_background_text,
                scoped_background_images=question.scoped_background_images
            )
            db.session.add(new_q)
            db.session.flush()

            new_questions.append({
                'id': new_q.id,
                'question_id': new_q.question_id,
                'stem': new_q.stem
            })

        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=question.section.exam_id,
            correction_type='split_question',
            original_data=json.dumps(original_data, ensure_ascii=False),
            corrected_data=json.dumps({
                'original_question_id': question_id,
                'new_questions': new_questions
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'成功拆分为{len(new_questions_data)}个题目',
            'questions': new_questions
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/reassign-figure', methods=['POST'])
def reassign_figure():
    """
    重新分配图表到指定题目
    请求体：
    {
        "figure_path": "img_xxx.png",
        "from_question_id": 10,
        "to_question_id": 11,
        "figure_type": "image"  # "image" or "scoped_background"
    }
    """
    try:
        data = request.json
        figure_path = data.get('figure_path', '')
        from_question_id = data.get('from_question_id')
        to_question_id = data.get('to_question_id')
        figure_type = data.get('figure_type', 'image')

        from_question = Question.query.get(from_question_id) if from_question_id else None
        to_question = Question.query.get(to_question_id)

        if not to_question:
            return jsonify({'success': False, 'error': '目标题目不存在'}), 404

        # 从原题目移除图表
        if from_question:
            if figure_type == 'image' and from_question.images:
                images = eval(from_question.images)
                images = [img for img in images if figure_path not in img]
                from_question.images = json.dumps(images, ensure_ascii=False)
            elif figure_type == 'scoped_background' and from_question.scoped_background_images:
                images = eval(from_question.scoped_background_images)
                images = [img for img in images if figure_path not in img]
                from_question.scoped_background_images = json.dumps(images, ensure_ascii=False)

        # 添加到目标题目
        if figure_type == 'image':
            images = eval(to_question.images) if to_question.images else []
            if figure_path not in images:
                images.append(figure_path)
            to_question.images = json.dumps(images, ensure_ascii=False)
        else:
            images = eval(to_question.scoped_background_images) if to_question.scoped_background_images else []
            if figure_path not in images:
                images.append(figure_path)
            to_question.scoped_background_images = json.dumps(images, ensure_ascii=False)

        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=to_question.section.exam_id,
            correction_type='reassign_figure',
            original_data=json.dumps({
                'figure_path': figure_path,
                'from_question_id': from_question_id
            }, ensure_ascii=False),
            corrected_data=json.dumps({
                'to_question_id': to_question_id,
                'figure_type': figure_type
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': '图表重新分配成功'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/change-section', methods=['POST'])
def change_section():
    """
    将题目移动到另一个大题
    请求体：
    {
        "question_id": 10,
        "new_section_id": 3
    }
    """
    try:
        data = request.json
        question_id = data.get('question_id')
        new_section_id = data.get('new_section_id')

        question = Question.query.get(question_id)
        new_section = Section.query.get(new_section_id)

        if not question or not new_section:
            return jsonify({'success': False, 'error': '题目或大题不存在'}), 404

        # 记录原始数据
        original_section_id = question.section_id

        # 移动题目
        question.section_id = new_section_id
        db.session.commit()

        # 记录修正操作
        correction = CorrectionRecord(
            exam_id=new_section.exam_id,
            correction_type='change_section',
            original_data=json.dumps({
                'question_id': question_id,
                'original_section_id': original_section_id
            }, ensure_ascii=False),
            corrected_data=json.dumps({
                'new_section_id': new_section_id
            }, ensure_ascii=False)
        )
        db.session.add(correction)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': '题目已移动到新大题'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/history/<int:exam_id>', methods=['GET'])
def get_correction_history(exam_id):
    """
    获取某份试卷的所有修正记录
    """
    try:
        corrections = CorrectionRecord.query.filter_by(exam_id=exam_id).order_by(
            CorrectionRecord.created_at.desc()
        ).all()

        return jsonify({
            'success': True,
            'corrections': [c.to_dict() for c in corrections],
            'total': len(corrections)
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@correction_bp.route('/undo/<int:correction_id>', methods=['POST'])
def undo_correction(correction_id):
    """
    撤销某个修正操作
    注意：这是一个简化实现，实际生产环境需要更复杂的回滚逻辑
    """
    try:
        correction = CorrectionRecord.query.get(correction_id)
        if not correction:
            return jsonify({'success': False, 'error': '修正记录不存在'}), 404

        # 根据修正类型执行撤销操作
        # TODO: 实现完整的撤销逻辑

        return jsonify({
            'success': True,
            'message': '撤销功能待实现'
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
