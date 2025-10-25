# -*- coding: utf-8 -*-
"""
Flask后端应用
提供Web API接口：文件上传、解析、生成PPT、下载等
"""

from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime

from config import *
from models import db, init_db, clear_db, User, Exam, Section, Question, PPTRecord
from parser import parse_word_document
from generator import generate_ppt
from debug_api import debug_bp
from correction_api import correction_bp
from themes import list_themes


# ============================================
# 创建Flask应用
# ============================================
app = Flask(__name__)

# 配置
app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = SQLALCHEMY_TRACK_MODIFICATIONS
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 启用跨域支持（前后端分离需要）
CORS(app)

# 初始化数据库
init_db(app)

# 注册蓝图
app.register_blueprint(debug_bp)
app.register_blueprint(correction_bp)


# ============================================
# 辅助函数
# ============================================
def allowed_file(filename):
    """
    检查文件扩展名是否允许
    
    参数:
        filename: 文件名
    返回:
        bool: 是否允许
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_or_create_user(username='default_user'):
    """
    获取或创建默认用户
    本地版本使用默认用户，云端版本会改为真实用户
    
    参数:
        username: 用户名
    返回:
        User: 用户对象
    """
    user = User.query.filter_by(username=username).first()
    if not user:
        user = User(username=username, email=f'{username}@example.com')
        db.session.add(user)
        db.session.commit()
    return user


# ============================================
# API路由
# ============================================

@app.route('/')
def index():
    """
    首页：返回前端页面
    """
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend')
    return send_from_directory(frontend_dir, 'index.html')


@app.route('/<path:filename>')
def serve_frontend(filename):
    """
    服务前端静态文件
    """
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend')
    return send_from_directory(frontend_dir, filename)


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    上传Word文档
    
    请求: multipart/form-data
        - file: Word文档文件
    
    返回: JSON
        - success: 是否成功
        - exam_id: 试卷ID
        - message: 消息
    """
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': '未选择文件'}), 400
        
        file = request.files['file']
        
        # 检查文件名
        if file.filename == '':
            return jsonify({'success': False, 'message': '文件名为空'}), 400
        
        # 检查文件扩展名
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'message': '只支持.docx格式'}), 400
        
        # 保存文件
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        saved_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
        file.save(file_path)
        
        file_size = os.path.getsize(file_path)
        
        # 获取或创建用户
        user = get_or_create_user()
        
        # 创建试卷记录
        exam = Exam(
            user_id=user.id,
            name=filename,
            file_path=file_path,
            file_size=file_size,
            status='pending'
        )
        db.session.add(exam)
        db.session.commit()
        
        print(f"✓ 文件上传成功: {filename} (ID: {exam.id})")
        
        return jsonify({
            'success': True,
            'exam_id': exam.id,
            'filename': filename,
            'file_size': file_size,
            'message': '文件上传成功'
        })
        
    except Exception as e:
        print(f"✗ 文件上传失败: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/parse/<int:exam_id>', methods=['POST'])
def parse_exam(exam_id):
    """
    解析试卷
    
    参数:
        exam_id: 试卷ID
    
    返回: JSON
        - success: 是否成功
        - statistics: 统计信息
        - message: 消息
    """
    try:
        # 获取试卷记录
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'message': '试卷不存在'}), 404
        
        # 更新状态为解析中
        exam.status = 'parsing'
        db.session.commit()
        
        print(f"\n开始解析试卷: {exam.name}")
        
        # 解析Word文档
        parsed_data = parse_word_document(exam.file_path)
        
        # 保存解析结果到数据库
        exam.title = parsed_data.get('title', '')
        
        # 保存大题
        for i, section_data in enumerate(parsed_data['sections']):
            section = Section(
                exam_id=exam.id,
                section_number=section_data['section_number'],
                section_title=section_data['section_title'],
                section_score=section_data['section_score'],
                order_index=i + 1,
                background_text=section_data['background_text'],
                background_images=json.dumps(section_data['background_images']),
                background_tables=json.dumps(section_data['background_tables'])
            )
            db.session.add(section)
            db.session.flush()  # 获取section.id
            
            # 保存题目
            for question_data in section_data['questions']:
                question = Question(
                    section_id=section.id,
                    question_id=question_data['question_id'],
                    order_index=question_data['order_index'],
                    parent_stem=question_data['parent_stem'],
                    stem=question_data['stem'],
                    score=question_data['score'],
                    question_type=question_data['question_type'],
                    options=json.dumps(question_data['options'], ensure_ascii=False),
                    images=json.dumps(question_data['images']),
                    tables=json.dumps(question_data['tables']),
                    scoped_background_text=question_data.get('scoped_background_text'),
                    scoped_background_images=json.dumps(question_data.get('scoped_background_images', []))
                )
                db.session.add(question)
        
        # 更新试卷状态和统计信息
        exam.status = 'completed'
        exam.parsed_at = datetime.now()
        exam.statistics = json.dumps(parsed_data['statistics'], ensure_ascii=False)
        
        db.session.commit()
        
        print(f"✓ 解析完成: {parsed_data['statistics']['question_count']}个讲评单元")
        
        return jsonify({
            'success': True,
            'statistics': parsed_data['statistics'],
            'message': '解析完成'
        })
        
    except Exception as e:
        # 更新状态为失败
        if exam:
            exam.status = 'failed'
            exam.error_message = str(e)
            db.session.commit()
        
        print(f"✗ 解析失败: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/generate/<int:exam_id>', methods=['POST'])
def generate_ppt_file(exam_id):
    """
    生成PPT

    参数:
        exam_id: 试卷ID
        theme: (可选) PPT主题名称，通过JSON body传递

    返回: JSON
        - success: 是否成功
        - ppt_id: PPT记录ID
        - slide_count: 页数
        - message: 消息
    """
    try:
        # 获取主题参数（如果有）
        theme = None
        if request.is_json:
            data = request.get_json()
            theme = data.get('theme')
        
        print(f"\n📥 收到生成PPT请求:")
        print(f"   - 试卷ID: {exam_id}")
        print(f"   - 主题参数: {theme}")
        print(f"   - 请求数据: {request.get_json() if request.is_json else 'No JSON'}")

        # 获取试卷记录
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'message': '试卷不存在'}), 404

        if exam.status != 'completed':
            return jsonify({'success': False, 'message': '试卷尚未解析完成'}), 400

        theme_info = f" (主题: {theme})" if theme else " (使用默认主题)"
        print(f"🚀 开始生成PPT: {exam.name}{theme_info}")
        
        # 从数据库读取解析后的数据
        exam_data = {
            'title': exam.title,
            'sections': []
        }
        
        # 构造图表语义编号映射（若统计里存在）
        figure_map = {}
        try:
            if exam.statistics:
                stats = json.loads(exam.statistics)
                figure_map = stats.get('figure_map') or {}
        except Exception:
            pass

        for section in exam.sections:
            section_dict = section.to_dict()
            section_dict['questions'] = []
            
            for question in section.questions:
                q = question.to_dict()
                # 为每个图片追加语义编号对象数组 *_ex（向下兼容原有字符串数组）
                def enrich(img_list):
                    ex = []
                    for p in img_list or []:
                        meta = figure_map.get(p)
                        if meta:
                            ex.append({'path': p, **meta})
                        else:
                            # 兜底：推断kind与label
                            label = '图'  # 默认图
                            kind = '图'
                            import os, re
                            name = os.path.basename(p)
                            m = re.search(r'(图|表)\s*(\d+)', name)
                            num = None
                            if m:
                                kind = m.group(1)
                                num = int(m.group(2))
                                label = f"{kind}{num}"
                            ex.append({'path': p, 'label': label, 'kind': kind, 'number': num})
                    return ex

                q['images_ex'] = enrich(json.loads(question.images) if question.images else [])
                q['scoped_background_images_ex'] = enrich(json.loads(question.scoped_background_images) if question.scoped_background_images else [])
                section_dict['questions'].append(q)
            
            exam_data['sections'].append(section_dict)
        
        # 生成输出文件名
        output_filename = f"{exam.name.rsplit('.', 1)[0]}_讲评PPT.pptx"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)

        # 生成PPT（传递主题参数）
        result = generate_ppt(exam_data, output_path, theme=theme)
        
        # 检查是否已存在该试卷的PPT记录
        ppt_record = PPTRecord.query.filter_by(exam_id=exam.id).first()
        
        if ppt_record:
            # 更新已有记录
            print(f"  [更新] 更新已有PPT记录 (ID: {ppt_record.id})")
            ppt_record.filename = output_filename
            ppt_record.file_path = output_path
            ppt_record.file_size = result['file_size']
            ppt_record.slide_count = result['slide_count']
            ppt_record.status = 'completed'
            ppt_record.generated_at = datetime.now()
        else:
            # 创建新记录
            print(f"  [新建] 创建新的PPT记录")
            ppt_record = PPTRecord(
                exam_id=exam.id,
                filename=output_filename,
                file_path=output_path,
                file_size=result['file_size'],
                slide_count=result['slide_count'],
                status='completed'
            )
            db.session.add(ppt_record)
        
        db.session.commit()
        
        print(f"✓ PPT生成完成 (ID: {ppt_record.id})")
        
        return jsonify({
            'success': True,
            'ppt_id': ppt_record.id,
            'slide_count': result['slide_count'],
            'file_size': result['file_size'],
            'message': 'PPT生成完成'
        })
        
    except Exception as e:
        print(f"✗ PPT生成失败: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/image', methods=['GET'])
def serve_image():
    """
    提供图片访问
    
    参数:
        path: base64编码的图片路径
    
    返回: 图片文件
    """
    try:
        import base64
        
        # 获取base64编码的路径
        encoded_path = request.args.get('path')
        if not encoded_path:
            return jsonify({'success': False, 'message': '缺少path参数'}), 400
        
        # 解码路径
        try:
            image_path = base64.b64decode(encoded_path).decode('utf-8')
        except Exception as e:
            return jsonify({'success': False, 'message': f'路径解码失败: {str(e)}'}), 400
        
        # 如果是绝对路径，直接使用
        if os.path.isabs(image_path):
            full_path = image_path
        else:
            # 相对路径，尝试从几个可能的位置查找
            possible_paths = [
                os.path.join(UPLOAD_DIR, image_path),
                os.path.join(IMAGE_DIR, image_path),
                os.path.join(os.path.dirname(UPLOAD_DIR), image_path),
                image_path
            ]
            
            full_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    full_path = path
                    break
        
        if not full_path or not os.path.exists(full_path):
            return jsonify({'success': False, 'message': f'图片不存在: {image_path}'}), 404
        
        # 根据文件扩展名确定MIME类型
        ext = os.path.splitext(full_path)[1].lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.webp': 'image/webp'
        }
        mimetype = mime_types.get(ext, 'image/png')
        
        # 返回图片文件
        return send_file(full_path, mimetype=mimetype)
        
    except Exception as e:
        print(f"✗ 图片访问失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/download/<int:ppt_id>', methods=['GET'])
def download_ppt(ppt_id):
    """
    下载PPT
    
    参数:
        ppt_id: PPT记录ID
    
    返回: PPT文件
    """
    try:
        # 获取PPT记录
        ppt_record = PPTRecord.query.get(ppt_id)
        if not ppt_record:
            return jsonify({'success': False, 'message': 'PPT不存在'}), 404
        
        # 检查文件是否存在
        if not os.path.exists(ppt_record.file_path):
            return jsonify({'success': False, 'message': 'PPT文件不存在'}), 404
        
        print(f"✓ 下载PPT: {ppt_record.filename}")
        
        # 发送文件
        return send_file(
            ppt_record.file_path,
            as_attachment=True,
            download_name=ppt_record.filename,
            mimetype='application/vnd.openxmlformats-officedocument.presentationml.presentation'
        )
        
    except Exception as e:
        print(f"✗ 下载失败: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/themes', methods=['GET'])
def get_themes():
    """
    获取所有可用的PPT主题

    返回: JSON
        - success: 是否成功
        - themes: 主题列表
    """
    try:
        themes = list_themes()
        return jsonify({
            'success': True,
            'themes': themes
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/exams', methods=['GET'])
def list_exams():
    """
    列出所有试卷

    返回: JSON
        - success: 是否成功
        - exams: 试卷列表
    """
    try:
        user = get_or_create_user()
        exams = Exam.query.filter_by(user_id=user.id).order_by(Exam.uploaded_at.desc()).all()
        
        exams_list = []
        for exam in exams:
            exam_dict = exam.to_dict()
            
            # 添加PPT信息
            if exam.ppt_record:
                exam_dict['ppt'] = exam.ppt_record.to_dict()
            else:
                exam_dict['ppt'] = None
            
            exams_list.append(exam_dict)
        
        return jsonify({
            'success': True,
            'exams': exams_list
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/exam/<int:exam_id>', methods=['GET'])
def get_exam_detail(exam_id):
    """
    获取试卷详情（包含所有题目信息）
    
    参数:
        exam_id: 试卷ID
    
    返回: JSON
        - success: 是否成功
        - exam: 试卷基本信息
        - sections: 大题列表（包含所有小题）
    """
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'message': '试卷不存在'}), 404
        
        # 读取语义编号映射
        figure_map = {}
        try:
            if exam.statistics:
                stats = json.loads(exam.statistics)
                figure_map = stats.get('figure_map') or {}
        except Exception:
            figure_map = {}
        
        def enrich(img_list):
            ex = []
            for p in img_list or []:
                meta = figure_map.get(p)
                if meta:
                    ex.append({'path': p, **meta})
                else:
                    # 兜底从文件名推断
                    import os, re
                    name = os.path.basename(p)
                    m = re.search(r'(图|表)\s*(\d+)', name)
                    if m:
                        kind = m.group(1)
                        num = int(m.group(2))
                        ex.append({'path': p, 'label': f"{kind}{num}", 'kind': kind, 'number': num})
                    else:
                        ex.append({'path': p, 'label': '图', 'kind': '图', 'number': None})
            return ex
        
        # 获取所有大题和小题
        sections_data = []
        for section in exam.sections:
            section_dict = {
                'id': section.id,
                'number': section.section_number,
                'title': section.section_title or '',
                'background_text': section.background_text,
                'background_images': json.loads(section.background_images) if section.background_images else [],
                'questions': []
            }
            # 辅助：返回大题背景图片的语义编号
            section_dict['background_images_ex'] = enrich(section_dict['background_images'])
            
            # 获取该大题下的所有小题
            for question in section.questions:
                question_dict = {
                    'id': question.id,
                    'number': question.question_id,
                    'full_number': question.question_id,
                    'score': question.score or '',
                    'question_type': question.question_type or '',
                    'content': question.stem,
                    'options': json.loads(question.options) if question.options else [],
                    'images': json.loads(question.images) if question.images else [],
                    'scoped_background_text': question.scoped_background_text,
                    'scoped_background_images': json.loads(question.scoped_background_images) if question.scoped_background_images else []
                }
                # 辅助：返回题图与题组背景图的语义编号
                question_dict['images_ex'] = enrich(question_dict['images'])
                question_dict['scoped_background_images_ex'] = enrich(question_dict['scoped_background_images'])
                
                section_dict['questions'].append(question_dict)
            
            sections_data.append(section_dict)
        
        return jsonify({
            'success': True,
            'exam': exam.to_dict(),
            'sections': sections_data
        })
        
    except Exception as e:
        print(f"获取试卷详情失败: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/exam/<int:exam_id>', methods=['DELETE'])
def delete_exam(exam_id):
    """
    删除试卷及相关数据
    
    参数:
        exam_id: 试卷ID
    
    返回: JSON
        - success: 是否成功
        - message: 消息
    """
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({'success': False, 'message': '试卷不存在'}), 404
        
        # 删除文件
        if os.path.exists(exam.file_path):
            os.remove(exam.file_path)
        
        # 删除PPT文件
        if exam.ppt_record and os.path.exists(exam.ppt_record.file_path):
            os.remove(exam.ppt_record.file_path)
        
        # 删除数据库记录（级联删除）
        db.session.delete(exam)
        db.session.commit()
        
        print(f"✓ 删除试卷: {exam.name}")
        
        return jsonify({
            'success': True,
            'message': '删除成功'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/clear_all', methods=['POST'])
def clear_all_data():
    """
    清空所有数据（仅用于测试）
    
    返回: JSON
        - success: 是否成功
        - message: 消息
    """
    try:
        # 清空数据库
        clear_db(app)
        
        # 清空上传文件
        for filename in os.listdir(UPLOAD_FOLDER):
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
        
        # 清空输出文件
        for filename in os.listdir(OUTPUT_FOLDER):
            file_path = os.path.join(OUTPUT_FOLDER, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
        
        print("✓ 所有数据已清空")
        
        return jsonify({
            'success': True,
            'message': '所有数据已清空'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/exam/<int:exam_id>/report', methods=['GET'])
def generate_exam_markdown_report(exam_id):
    """
    生成试卷解析Markdown报告

    参数:
        exam_id: 试卷ID

    返回:
        - Markdown格式的报告文本
    """
    try:
        from verify_exam import generate_exam_report as gen_report
        from io import StringIO
        import sys

        # 重定向stdout来捕获输出
        old_stdout = sys.stdout
        sys.stdout = mystdout = StringIO()

        # 生成报告（不保存到文件）
        try:
            exam = Exam.query.get(exam_id)
            if not exam:
                sys.stdout = old_stdout
                return jsonify({'success': False, 'message': '试卷不存在'}), 404

            # 查询所有大题和题目
            sections = Section.query.filter_by(exam_id=exam_id).order_by(Section.order_index).all()

            # 生成报告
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

            report = '\n'.join(lines)

        finally:
            sys.stdout = old_stdout

        # 返回文本响应
        from flask import Response
        return Response(report, mimetype='text/markdown', headers={
            'Content-Disposition': f'inline; filename=exam_{exam_id}_report.md'
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================
# 启动应用
# ============================================
if __name__ == '__main__':
    print("\n" + "="*50)
    print("试卷转PPT系统 - 启动中...")
    print("="*50)
    
    # 运行Flask应用
    app.run(
        host='0.0.0.0',  # 允许外部访问
        port=5002,
        debug=True  # 开发模式，自动重载
    )


