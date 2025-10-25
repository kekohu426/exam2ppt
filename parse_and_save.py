#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
解析黄浦试卷并保存到数据库
"""

from backend.parser import WordParser
from backend.models import db, Exam, Section, Question, User
from backend.app import app
import json
import os

# 清理数据库
with app.app_context():
    db.drop_all()
    db.create_all()
    print("✓ 数据库初始化完成")
    
    # 创建默认用户
    if not User.query.filter_by(username='default_user').first():
        default_user = User(username='default_user')
        db.session.add(default_user)
        db.session.commit()
        print("默认用户已创建")
    
    # 确保uploads/parsed_images目录存在
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'parsed_images'), exist_ok=True)

# 解析试卷
print("\n开始解析试卷...")
parser = WordParser('/Users/keko/Downloads/word2ppt10月6日/阿娇测试试卷/黄浦/25-04 高三生物（黄浦）.docx')
result = parser.parse()

# 保存到数据库
print("\n保存到数据库...")
with app.app_context():
    file_path = '/Users/keko/Downloads/word2ppt10月6日/阿娇测试试卷/黄浦/25-04 高三生物（黄浦）.docx'
    exam = Exam(
        user_id=1,  # 默认用户
        name='25-04 高三生物（黄浦）',
        title=result.get('title', ''),
        file_path=file_path,
        file_size=os.path.getsize(file_path),
        status='completed'
    )
    db.session.add(exam)
    db.session.flush()
    
    for sec_data in result['sections']:
        section = Section(
            exam_id=exam.id,
            section_number=sec_data['section_number'],
            section_title=sec_data['section_title'],
            background_text=sec_data.get('background_text', ''),
            background_images=json.dumps(sec_data.get('background_images', []), ensure_ascii=False),
            order_index=len(exam.sections)
        )
        db.session.add(section)
        db.session.flush()
        
        for q_data in sec_data['questions']:
            question = Question(
                section_id=section.id,
                question_id=q_data['question_id'],
                order_index=q_data.get('order_index', 0),
                parent_stem=q_data.get('parent_stem', ''),
                stem=q_data.get('stem', ''),
                score=q_data.get('score', ''),
                question_type=q_data.get('question_type', ''),
                options=json.dumps(q_data.get('options', []), ensure_ascii=False),
                images=json.dumps(q_data.get('images', []), ensure_ascii=False),
                tables=json.dumps(q_data.get('tables', []), ensure_ascii=False),
                scoped_background_text=q_data.get('scoped_background_text', ''),
                scoped_background_images=json.dumps(q_data.get('scoped_background_images', []), ensure_ascii=False)
            )
            db.session.add(question)
    
    db.session.commit()
    print(f'\n✓ 试卷已保存到数据库（{len(result["sections"])}个大题）')

