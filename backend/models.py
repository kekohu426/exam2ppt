# -*- coding: utf-8 -*-
"""
数据库模型
定义用户、试卷、题目、PPT记录等数据表结构
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

# 创建数据库实例
db = SQLAlchemy()


# ============================================
# 用户表
# ============================================
class User(db.Model):
    """
    用户表：存储教师的基本信息
    后续部署到云端时，不同用户的数据完全隔离
    """
    __tablename__ = 'users'
    
    # 主键：用户ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # 用户名（唯一）
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # 邮箱（可选）
    email = db.Column(db.String(100), unique=True, nullable=True)
    
    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    
    # 关联：一个用户可以上传多份试卷
    exams = db.relationship('Exam', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def to_dict(self):
        """转换为字典格式，方便API返回JSON"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


# ============================================
# 试卷表
# ============================================
class Exam(db.Model):
    """
    试卷表：存储上传的试卷文件信息和解析状态
    """
    __tablename__ = 'exams'
    
    # 主键：试卷ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # 外键：所属用户ID
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # 试卷名称（原文件名）
    name = db.Column(db.String(200), nullable=False)
    
    # 试卷标题（从Word文档中提取的标题）
    title = db.Column(db.String(500), nullable=True)
    
    # 原始文件路径
    file_path = db.Column(db.String(500), nullable=False)
    
    # 文件大小（字节）
    file_size = db.Column(db.Integer, nullable=False)
    
    # 解析状态：pending(待解析), parsing(解析中), completed(已完成), failed(失败)
    status = db.Column(db.String(20), default='pending', nullable=False)
    
    # 错误信息（如果解析失败）
    error_message = db.Column(db.Text, nullable=True)
    
    # 上传时间
    uploaded_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    
    # 解析完成时间
    parsed_at = db.Column(db.DateTime, nullable=True)
    
    # 统计信息（JSON格式存储）
    # 例如：{"section_count": 4, "question_count": 41, "has_background": true}
    statistics = db.Column(db.Text, nullable=True)
    
    # 关联：一份试卷包含多个大题
    sections = db.relationship('Section', backref='exam', lazy=True, cascade='all, delete-orphan')
    
    # 关联：一份试卷生成一个PPT记录
    ppt_record = db.relationship('PPTRecord', backref='exam', uselist=False, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Exam {self.name}>'
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'title': self.title,
            'file_size': self.file_size,
            'status': self.status,
            'error_message': self.error_message,
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M:%S'),
            'parsed_at': self.parsed_at.strftime('%Y-%m-%d %H:%M:%S') if self.parsed_at else None,
            'statistics': json.loads(self.statistics) if self.statistics else None
        }


# ============================================
# 大题表
# ============================================
class Section(db.Model):
    """
    大题表：存储试卷中的大题信息（如"一、东北虎豹国家公园"）
    """
    __tablename__ = 'sections'
    
    # 主键：大题ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # 外键：所属试卷ID
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False, index=True)
    
    # 大题序号（如"一"、"二"）
    section_number = db.Column(db.String(10), nullable=False)
    
    # 大题标题（如"东北虎豹国家公园"）
    section_title = db.Column(db.String(500), nullable=True)
    
    # 大题分值（如"18分"）
    section_score = db.Column(db.String(20), nullable=True)
    
    # 大题排序（第几个大题）
    order_index = db.Column(db.Integer, nullable=False)
    
    # 背景材料文本
    background_text = db.Column(db.Text, nullable=True)
    
    # 背景材料图片路径（JSON数组，可能有多张图）
    background_images = db.Column(db.Text, nullable=True)
    
    # 背景材料表格路径（JSON数组）
    background_tables = db.Column(db.Text, nullable=True)
    
    # 关联：一个大题包含多个题目单元
    questions = db.relationship('Question', backref='section', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Section {self.section_number}、{self.section_title}>'
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'section_number': self.section_number,
            'section_title': self.section_title,
            'section_score': self.section_score,
            'order_index': self.order_index,
            'background_text': self.background_text,
            'background_images': json.loads(self.background_images) if self.background_images else [],
            'background_tables': json.loads(self.background_tables) if self.background_tables else []
        }


# ============================================
# 题目表（讲评单元）
# ============================================
class Question(db.Model):
    """
    题目表：存储每个讲评单元的信息
    每条记录对应PPT中的一页
    """
    __tablename__ = 'questions'
    
    # 主键：题目ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # 外键：所属大题ID
    section_id = db.Column(db.Integer, db.ForeignKey('sections.id'), nullable=False, index=True)
    
    # 题目编号（如"1-(1)"、"2"）
    question_id = db.Column(db.String(50), nullable=False)
    
    # 题目排序（在整份试卷中的顺序）
    order_index = db.Column(db.Integer, nullable=False)
    
    # 上级题干（如果是二级题，这里存储一级题的内容）
    parent_stem = db.Column(db.Text, nullable=True)
    
    # 本题题干
    stem = db.Column(db.Text, nullable=False)
    
    # 分值（如"2分"）
    score = db.Column(db.String(20), nullable=True)
    
    # 题型（如"单选"、"多选"、"编号选填"）
    question_type = db.Column(db.String(50), nullable=True)
    
    # 选项（JSON数组，如["A. xxx", "B. yyy"]）
    options = db.Column(db.Text, nullable=True)
    
    # 题干中的图片路径（JSON数组）
    images = db.Column(db.Text, nullable=True)
    
    # 题干中的表格路径（JSON数组）
    tables = db.Column(db.Text, nullable=True)
    
    # 题目组共享的背景文字
    scoped_background_text = db.Column(db.Text, nullable=True)
    
    # 题目组共享的背景图片（JSON数组）
    scoped_background_images = db.Column(db.Text, nullable=True)
    
    def __repr__(self):
        return f'<Question {self.question_id}>'
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'section_id': self.section_id,
            'question_id': self.question_id,
            'order_index': self.order_index,
            'parent_stem': self.parent_stem,
            'stem': self.stem,
            'content': self.stem,  # 前端使用 content 字段
            'score': self.score,
            'question_type': self.question_type,
            'options': json.loads(self.options) if self.options else [],
            'images': json.loads(self.images) if self.images else [],
            'tables': json.loads(self.tables) if self.tables else [],
            'scoped_background_text': self.scoped_background_text,
            'scoped_background_images': json.loads(self.scoped_background_images) if self.scoped_background_images else []
        }


# ============================================
# PPT记录表
# ============================================
class PPTRecord(db.Model):
    """
    PPT记录表：存储生成的PPT文件信息
    """
    __tablename__ = 'ppt_records'
    
    # 主键：记录ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # 外键：所属试卷ID（一对一关系）
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False, unique=True, index=True)
    
    # PPT文件名
    filename = db.Column(db.String(200), nullable=False)
    
    # PPT文件路径
    file_path = db.Column(db.String(500), nullable=False)
    
    # 文件大小（字节）
    file_size = db.Column(db.Integer, nullable=False)
    
    # PPT页数
    slide_count = db.Column(db.Integer, nullable=False)
    
    # 生成状态：generating(生成中), completed(已完成), failed(失败)
    status = db.Column(db.String(20), default='generating', nullable=False)
    
    # 错误信息
    error_message = db.Column(db.Text, nullable=True)
    
    # 生成时间
    generated_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    
    def __repr__(self):
        return f'<PPTRecord {self.filename}>'
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'filename': self.filename,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'slide_count': self.slide_count,
            'status': self.status,
            'error_message': self.error_message,
            'generated_at': self.generated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


# ============================================
# 修正记录表
# ============================================
class CorrectionRecord(db.Model):
    """
    修正记录表：记录用户对解析结果的手动修正
    用于学习常见格式模式，提升解析准确度
    """
    __tablename__ = 'correction_records'

    # 主键：修正记录ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # 关联的试卷ID
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False, index=True)

    # 修正类型：merge_sections, split_section, merge_questions, split_question,
    # reassign_figure, change_section, fix_question_number
    correction_type = db.Column(db.String(50), nullable=False, index=True)

    # 原始数据（JSON格式）
    # 例如：{"section_id": 3, "title": "一、东北虎豹", "questions": [1,2,3]}
    original_data = db.Column(db.Text, nullable=False)

    # 修正后数据（JSON格式）
    corrected_data = db.Column(db.Text, nullable=False)

    # 修正原因（可选，用户备注）
    reason = db.Column(db.Text, nullable=True)

    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    # 是否已应用到模板学习
    applied_to_template = db.Column(db.Boolean, default=False, nullable=False)

    def __repr__(self):
        return f'<CorrectionRecord {self.correction_type} for Exam {self.exam_id}>'

    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'correction_type': self.correction_type,
            'original_data': json.loads(self.original_data) if self.original_data else None,
            'corrected_data': json.loads(self.corrected_data) if self.corrected_data else None,
            'reason': self.reason,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'applied_to_template': self.applied_to_template
        }


# ============================================
# 格式模板表
# ============================================
class FormatTemplate(db.Model):
    """
    格式模板表：从修正记录中学习到的格式模式
    用于自动识别类似格式的试卷
    """
    __tablename__ = 'format_templates'

    # 主键：模板ID
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # 模板名称（例如："松江区格式"、"黄浦区格式"）
    name = db.Column(db.String(100), nullable=False)

    # 大题标题格式模式（正则表达式）
    # 例如："^（[一二三四五六七八九十]+）"
    section_pattern = db.Column(db.String(200), nullable=True)

    # 题号格式模式
    question_pattern = db.Column(db.String(200), nullable=True)

    # 表格识别关键词（JSON数组）
    # 例如：["表1", "数据统计", "实验组"]
    table_keywords = db.Column(db.Text, nullable=True)

    # 图片识别关键词（JSON数组）
    figure_keywords = db.Column(db.Text, nullable=True)

    # 应用次数
    applied_count = db.Column(db.Integer, default=0, nullable=False)

    # 成功率（0.0-1.0）
    success_rate = db.Column(db.Float, default=0.0, nullable=False)

    # 创建时间
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    # 最后更新时间
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    def __repr__(self):
        return f'<FormatTemplate {self.name}>'

    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'name': self.name,
            'section_pattern': self.section_pattern,
            'question_pattern': self.question_pattern,
            'table_keywords': json.loads(self.table_keywords) if self.table_keywords else [],
            'figure_keywords': json.loads(self.figure_keywords) if self.figure_keywords else [],
            'applied_count': self.applied_count,
            'success_rate': self.success_rate,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }


# ============================================
# 数据库初始化函数
# ============================================
def init_db(app):
    """
    初始化数据库
    在Flask应用启动时调用
    """
    db.init_app(app)
    
    with app.app_context():
        # 创建所有表
        db.create_all()
        print("✓ 数据库初始化完成")


def clear_db(app):
    """
    清空数据库（用于测试）
    删除所有表并重新创建
    """
    with app.app_context():
        # 删除所有表
        db.drop_all()
        # 重新创建所有表
        db.create_all()
        print("✓ 数据库已清空并重建")


