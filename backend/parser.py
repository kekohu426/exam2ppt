# -*- coding: utf-8 -*-
"""
Word文档解析模块
核心功能：解析Word试卷文档，提取题目结构和内容
"""

import re
import os
from docx import Document
from docx.table import Table
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.text.paragraph import Paragraph
from config import REGEX_PATTERNS, TITLE_KEYWORDS, NOTICE_KEYWORDS
from config import UPLOAD_FOLDER
from uuid import uuid4
import json
from collections import deque


class WordParser:
    """
    Word文档解析器类
    负责解析试卷Word文档，识别题目结构
    """
    
    def __init__(self, docx_path):
        """
        初始化解析器
        
        参数:
            docx_path: Word文档的文件路径
        """
        self.docx_path = docx_path
        self.doc = None  # Word文档对象
        self.result = {
            'title': '',          # 试卷标题
            'sections': [],       # 大题列表
            'source_path': docx_path  # 源文件路径（渲染兜底用）
        }
        self.current_section = None  # 当前正在处理的大题
        self.current_level1 = None   # 当前正在处理的一级题
        self.question_units = []     # 所有讲评单元列表
        self.image_dir = os.path.join(UPLOAD_FOLDER, 'parsed_images')
        os.makedirs(self.image_dir, exist_ok=True)
        self._image_counter = 0
        # 局部共享背景（例如19-21题共用一段背景材料）
        self.active_background = {'text': '', 'images': []}
        # 图表池：用于语义规则归属（图表编号 → 路径映射）
        self.figure_pool = {}  # {'图1': 'path/to/img1.png', '表1': 'path/to/table1.png'}
        self.figure_position_map = {}  # 记录图表出现的位置（用于位置规则兜底）
        # 记录最近出现的段落文本，供表格语义编号判定使用（例如“见表1”）
        self._recent_paragraph_texts = deque(maxlen=5)
        
    def parse(self):
        """
        主解析方法
        返回解析后的结构化数据
        """
        try:
            # 1. 打开Word文档
            self.doc = Document(self.docx_path)
            print(f"✓ 成功打开Word文档: {os.path.basename(self.docx_path)}")
            
            # 2. 提取试卷标题（前3段中包含关键词的段落）
            self._extract_title()
            
            # 3. 构建段落索引（用于查找相邻段落的context）
            self.all_paragraphs = list(self.doc.paragraphs)
            self.para_index_map = {id(para): i for i, para in enumerate(self.all_paragraphs)}
            
            # 4. 遍历所有段落和表格，按照在文档中的顺序处理
            for block in self._iter_block_items():
                if isinstance(block, Paragraph):
                    self._process_paragraph(block)
                elif isinstance(block, Table):
                    self._process_table(block)
            
            # 5. 处理最后一个一级题（可能是独立题目）
            self._finalize_level1_question()
            
            # 6. 构建最终结果
            self._build_result()
            
            print(f"✓ 解析完成: 识别到{len(self.result['sections'])}个大题, {len(self.question_units)}个讲评单元")
            return self.result
            
        except Exception as e:
            print(f"✗ 解析失败: {str(e)}")
            raise e
    
    def _iter_block_items(self):
        """
        按照文档顺序迭代段落和表格
        Word文档由段落(paragraph)和表格(table)组成，需要按原始顺序遍历
        
        返回: 迭代器，每次返回一个Paragraph或Table对象
        """
        parent = self.doc.element.body
        for child in parent.iterchildren():
            if isinstance(child, CT_P):
                # 段落
                yield Paragraph(child, self.doc)
            elif isinstance(child, CT_Tbl):
                # 表格
                yield Table(child, self.doc)
    
    def _extract_title(self):
        """
        提取试卷标题
        规则：前5段中，包含"试卷"、"测试"、"考试"等关键词的段落
        同时提取标题段落中的图片（如logo等）
        """
        for i, para in enumerate(self.doc.paragraphs[:5]):
            text = para.text.strip()
            # 检查是否包含标题关键词
            if any(keyword in text for keyword in TITLE_KEYWORDS):
                self.result['title'] = text
                print(f"  识别到试卷标题: {text}")
                
                # 提取标题段落中的图片（通常是logo或装饰图）
                images = self._extract_images_from_paragraph(para)
                if images:
                    # 将标题图片存储为全局属性，稍后可以放在第一页或忽略
                    self.result['title_images'] = images
                    print(f"  → 提取标题图片 {len(images)}张")
                break
    
    def _process_paragraph(self, para):
        """
        处理单个段落
        判断段落类型并调用相应的处理方法
        
        参数:
            para: Paragraph对象
        """
        # 先提取图片（即使段落没有文字也可能包含图片），延迟分配
        images = self._extract_images_from_paragraph(para)
        text = para.text.strip()
        
        # 先记录到最近段落缓存，供后续表格语义编号参考
        self._recent_paragraph_texts.append(text)
        
        # 【修复】如果段落没有文本但有图片，放入图表池等待语义规则分配
        if not text:
            if images:
                # 查找相邻段落的文本作为context（图表标注通常在前一段或后一段）
                context_text = ''
                try:
                    para_idx = self.para_index_map.get(id(para))
                    if para_idx is not None:
                        # 优先查找后一段（如"图3"标注在图片下方）
                        if para_idx + 1 < len(self.all_paragraphs):
                            next_text = self.all_paragraphs[para_idx + 1].text.strip()
                            if next_text and len(next_text) < 50:  # 短文本更可能是标注
                                context_text = next_text
                        # 如果后一段没有，查找前一段
                        if not context_text and para_idx > 0:
                            prev_text = self.all_paragraphs[para_idx - 1].text.strip()
                            if prev_text:
                                context_text = prev_text[-100:]  # 取前一段末尾100字符
                except:
                    pass
                
                for img_path in images:
                    self._add_to_figure_pool(img_path, context_text)
                
                # 记录位置（位置规则）
                position_key = None
                if self.current_level1:
                    position_key = f"question_{self.current_level1['id']}"
                elif self.question_units:
                    position_key = f"question_{self.question_units[-1]['question_id']}"
                elif self.current_section:
                    position_key = f"section_{self.current_section['section_number']}"
                
                if position_key:
                    for img_path in images:
                        if img_path not in self.figure_position_map:
                            self.figure_position_map[img_path] = position_key
            return
        
        # 跳过注意事项
        if self._is_notice(text):
            return
        
        # 判断段落类型
        para_type, content = self._identify_paragraph_type(text)
        
        # 根据类型处理
        if para_type == 'section':
            self._handle_section(content, para)
        elif para_type == 'background':
            self._handle_background(text, images)
        elif para_type == 'scoped_background':
            self._set_active_background(text, images)
        elif para_type == 'question_level1':
            self._handle_level1_question(content, text, para, images)
        elif para_type == 'question_level2':
            self._handle_level2_question(content, text, para, images)
        elif para_type == 'option':
            self._handle_option(content, images)
        else:
            # 其他类型但包含图片：先放入图表池，等待语义规则分配
            if images:
                # 尝试从周围文本推断图表编号
                for img_path in images:
                    # 自动编号：按出现顺序给图表编号
                    self._add_to_figure_pool(img_path, text)
                
                # 位置规则兜底：如果语义规则无法归属，记录当前位置
                position_key = None
                if self.current_level1:
                    position_key = f"question_{self.current_level1['id']}"
                elif self.question_units:
                    position_key = f"question_{self.question_units[-1]['question_id']}"
                elif self.current_section:
                    position_key = f"section_{self.current_section['section_number']}"
                
                if position_key:
                    for img_path in images:
                        if img_path not in self.figure_position_map:
                            self.figure_position_map[img_path] = position_key
    
    def _process_table(self, table):
        """
        处理表格：将表格转换为图片并保存
        
        参数:
            table: Table对象
        
        修复说明：
        - 表格也加入图表池，使用语义规则归属
        - 尝试从表格内容中提取"表X"标注作为context
        """
        try:
            # 将表格转换为图片
            table_img_path = self._table_to_image(table)
            
            if not table_img_path:
                return
            
            # 【修复】构造更可靠的context：优先使用表格附近的段落（最近若干段）
            context_text = ''
            try:
                # 近邻段落（出现表格前最近的若干条）
                if getattr(self, '_recent_paragraph_texts', None):
                    context_text = '\n'.join(list(self._recent_paragraph_texts)[-5:])
                # 检查表格第一行第一个单元格（常见的标注位置）
                if table.rows and len(table.rows) > 0:
                    first_cell = table.rows[0].cells[0] if table.rows[0].cells else None
                    if first_cell is not None:
                        cell_text = first_cell.text.strip()
                        if cell_text:
                            context_text = (context_text + '\n' + cell_text).strip()
            except Exception:
                pass
            
            # 将表格加入图表池，使用语义规则分配
            self._add_to_figure_pool(table_img_path, context_text)
            
            # 记录位置（位置规则兜底）
            position_key = None
            if self.current_section:
                position_key = f"section_{self.current_section['section_number']}"
            
            if position_key and table_img_path not in self.figure_position_map:
                self.figure_position_map[table_img_path] = position_key
                
        except Exception as e:
            print(f" ⚠️  表格转图片失败: {e}")
    
    def _table_to_image(self, table):
        """
        将Word表格转换为图片
        
        参数:
            table: Table对象
        返回:
            str: 图片路径，失败返回None
        """
        try:
            import matplotlib.pyplot as plt
            import matplotlib
            matplotlib.use('Agg')  # 不显示图形界面
            from matplotlib import font_manager, rcParams
            import numpy as np
            
            # 读取表格数据
            data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                data.append(row_data)
            
            if not data:
                return None
            
            # 配置中文字体，避免表格文字乱码
            candidate_fonts = [
                'Microsoft YaHei', 'PingFang SC', 'Heiti SC', 'SimHei', 'Songti SC',
                'Arial Unicode MS'
            ]
            chosen_font = None
            for fname in candidate_fonts:
                try:
                    path = font_manager.findfont(fname, fallback_to_default=False)
                    if path:
                        chosen_font = fname
                        break
                except Exception:
                    pass
            if chosen_font:
                rcParams['font.sans-serif'] = [chosen_font] + rcParams.get('font.sans-serif', [])
            rcParams['axes.unicode_minus'] = False

            # 创建图形
            fig, ax = plt.subplots(figsize=(12, len(data) * 0.6 + 1))
            ax.axis('off')
            
            # 创建表格
            mpl_table = ax.table(
                cellText=data,
                cellLoc='center',
                loc='center',
                bbox=[0, 0, 1, 1]
            )
            
            # 设置样式
            mpl_table.auto_set_font_size(False)
            mpl_table.set_fontsize(10)
            # 为所有单元格设置字体（中文友好）
            if chosen_font:
                for (_, _), cell in mpl_table.get_celld().items():
                    try:
                        cell.get_text().set_fontproperties(font_manager.FontProperties(family=chosen_font))
                    except Exception:
                        pass
            mpl_table.scale(1, 2)
            
            # 设置表头样式（第一行）
            for i in range(len(data[0])):
                cell = mpl_table[(0, i)]
                cell.set_facecolor('#E0E0E0')
                cell.set_text_props(weight='bold')
            
            # 设置边框
            for key, cell in mpl_table.get_celld().items():
                cell.set_edgecolor('black')
                cell.set_linewidth(1)
            
            # 保存图片
            table_idx = len([f for f in os.listdir(self.image_dir) if f.startswith('table_')])
            img_filename = f"table_{table_idx}_{abs(hash(str(data)))}.png"
            img_path = os.path.join(self.image_dir, img_filename)
            
            plt.savefig(img_path, bbox_inches='tight', dpi=150, pad_inches=0.1)
            plt.close()
            
            return img_path
            
        except Exception as e:
            print(f" ⚠️  表格转图片异常: {e}")
            return None
    
    def _is_notice(self, text):
        """
        判断是否为注意事项段落
        
        参数:
            text: 段落文本
        返回:
            bool: 是否为注意事项
        """
        return any(keyword in text for keyword in NOTICE_KEYWORDS)
    
    def _identify_paragraph_type(self, text):
        """
        识别段落类型
        使用正则表达式判断段落是大题、一级题、二级题、选项还是背景材料

        参数:
            text: 段落文本
        返回:
            tuple: (类型, 提取的内容)
        """
        # 1. 检查是否为大题标题（尝试多种格式）
        for pattern in REGEX_PATTERNS['section_patterns']:
            match = re.match(pattern, text)
            if match:
                # 过滤说明性段落
                instruction_keywords = REGEX_PATTERNS.get('instruction_keywords', [])
                if any(keyword in text for keyword in instruction_keywords):
                    # 这是说明性文字，不是大题
                    continue
                # 过滤题干（包含题干特征关键词的段落）
                question_stem_markers = REGEX_PATTERNS.get('question_stem_markers', [])
                if any(marker in text for marker in question_stem_markers):
                    # 这是题干，不是大题标题
                    continue
                return 'section', self._parse_section_title(text)
        
        # 2. 检查是否为一级题号
        match = re.match(REGEX_PATTERNS['question_level1'], text)
        if match:
            return 'question_level1', self._parse_question(text)
        
        # 3. 检查是否为二级题号
        match = re.match(REGEX_PATTERNS['question_level2'], text)
        if match:
            return 'question_level2', self._parse_question(text)
        
        # 3.5. 【新增】特殊情况：无题号但明确是题目的段落
        # 特征：包含填空符号（_____）、包含特定关键词（如"经基因测序"等）
        if self.current_section and ('_____' in text or '____' in text):
            # 检查是否匹配特定的题目开头模式（如"经基因测序"）
            if text.startswith('经基因测序') or text.startswith('据题意') or text.startswith('根据') or text.startswith('分析'):
                # 这应该是一道题目，需要推断题号
                parsed = self._parse_question(text)
                # 推断题号：基于所有讲评单元的数量
                if not parsed['id']:
                    # 获取所有已创建的讲评单元，找出最大题号
                    max_num = 0
                    for unit in self.question_units:
                        qid = unit.get('question_id', '')
                        # 只考虑纯数字的题号
                        if qid.isdigit():
                            max_num = max(max_num, int(qid))
                    # 如果当前有一级题正在处理，也考虑它
                    if self.current_level1 and self.current_level1.get('id', '').isdigit():
                        max_num = max(max_num, int(self.current_level1['id']))
                    parsed['id'] = str(max_num + 1)
                return 'question_level1', parsed
        
        # 4. 检查是否为选项
        if re.match(REGEX_PATTERNS['option_letter'], text) or re.match(REGEX_PATTERNS['option_number'], text):
            return 'option', text
        
        # 5. 背景材料识别
        # 5.1 大题开头的背景
        if len(text) > 50 and self.current_section and not self.current_level1:
            return 'background', text
        # 5.2 大题中间出现的局部共享背景（例如"背景材料：""材料一："等）
        if self.current_section and (
            '背景材料' in text or '阅读材料' in text or '阅读下文' in text or '【材料' in text or text.startswith('材料')
        ):
            return 'scoped_background', text
        # 5.3 兜底规则：已开始出题后、当前不匹配题号/选项，但出现较长说明文字，视为局部共享背景
        if self.current_section and len(text) > 30:
            # 若本大题已有题目，且该段不以选项/题号开头
            if self.current_section.get('questions'):
                if not re.match(REGEX_PATTERNS['question_level1'], text) and \
                   not re.match(REGEX_PATTERNS['question_level2'], text) and \
                   not re.match(REGEX_PATTERNS['option_letter'], text) and \
                   not re.match(REGEX_PATTERNS['option_number'], text):
                    # 如果段落内未提取到图片，但包含"图/表"关键词，标记占位需求
                    return 'scoped_background', text
        
        # 6. 默认：其他类型（暂不处理）
        return 'other', text
    
    def _parse_section_title(self, text):
        """
        解析大题标题
        提取：序号、标题、分值
        支持多种格式：一、/ （一）/ 1、/ 第一题、/ 一 (空格分隔)

        参数:
            text: 大题文本（如"一、东北虎豹国家公园（18分）"）
        返回:
            dict: {'number': '一', 'title': '东北虎豹国家公园', 'score': '18分'}
        """
        # 尝试所有大题标题格式
        for pattern in REGEX_PATTERNS['section_patterns']:
            match = re.match(pattern, text)
            if match:
                number = match.group(1)
                rest = match.group(2)

                # 提取分值（如果有）
                score = None
                score_match = re.search(REGEX_PATTERNS['score'], rest)
                if score_match:
                    score = score_match.group(1) + '分'
                    rest = rest.replace(score_match.group(0), '').strip()

                # 清理标题中的括号（去除空括号或仅含分值的括号）
                rest = re.sub(r'[（(]\s*[）)]', '', rest).strip()

                return {
                    'number': number,
                    'title': rest,
                    'score': score
                }

        # 兜底：无法匹配任何格式
        return {'number': '', 'title': text, 'score': None}
    
    def _parse_question(self, text):
        """
        解析题目
        提取：题号、分值、题型、题干
        
        参数:
            text: 题目文本
        返回:
            dict: 包含题号、分值、题型、题干等信息
        """
        result = {
            'id': '',
            'score': None,
            'type': None,
            'stem': text
        }
        
        # 提取题号
        # 一级题号：1. 2. 3.
        match = re.match(r'^(\d+)[.、．]\s*(.+)', text)
        if match:
            result['id'] = match.group(1)
            rest = match.group(2)
        else:
            # 二级题号：（1）（2）
            match = re.match(r'^[（(](\d+)[）)]\s*(.+)', text)
            if match:
                result['id'] = f"({match.group(1)})"
                rest = match.group(2)
            else:
                # 特殊情况：无题号但内容明确是题目（如"经基因测序，发现..."）
                # 这种情况下，需要从上下文推断题号
                rest = text
        
        # 提取分值
        score_match = re.search(REGEX_PATTERNS['score'], rest)
        if score_match:
            result['score'] = score_match.group(1) + '分'
            rest = rest.replace(score_match.group(0), '').strip()
        
        # 提取题型
        type_match = re.search(REGEX_PATTERNS['question_type'], rest)
        if type_match:
            result['type'] = type_match.group(1)
            rest = rest.replace(type_match.group(0), '').strip()
        
        result['stem'] = rest
        return result
    
    def _handle_section(self, content, para):
        """
        处理大题标题
        
        参数:
            content: 解析后的大题信息字典
            para: 段落对象
        """
        # 完成上一个一级题（如果有）
        self._finalize_level1_question()
        
        # 创建新的大题
        self.current_section = {
            'section_number': content['number'],
            'section_title': content['title'],
            'section_score': content['score'],
            'background_text': '',
            'background_images': [],
            'background_tables': [],
            'questions': []
        }
        self.result['sections'].append(self.current_section)
        self.current_level1 = None
        # 重置局部背景
        self.active_background = {'text': '', 'images': []}
        
        print(f"  识别到大题: {content['number']}、{content['title']}")
    
    def _handle_background(self, text, images=None):
        """
        处理背景材料
        
        参数:
            text: 背景材料文本
        """
        if self.current_section:
            if self.current_section['background_text']:
                self.current_section['background_text'] += '\n' + text
            else:
                self.current_section['background_text'] = text
            if images:
                self.current_section['background_images'].extend(images)
    
    def _handle_level1_question(self, content, text, para, images=None):
        """
        处理一级题目
        
        参数:
            content: 解析后的题目信息
            text: 原始文本
            para: 段落对象
        
        修复说明：
        - 延迟finalize机制：不在识别到新题目时立即finalize前一题
        - 而是等收集完所有相关内容（选项、图表）后再finalize
        - 这样可以避免选项和图表被错误归属到前一个题目
        """
        # 完成上一个一级题（延迟finalize确保内容完整）
        self._finalize_level1_question()
        
        # 创建新的一级题（暂存，等待判断是题干还是独立题目）
        self.current_level1 = {
            'id': content['id'],
            'score': content['score'],
            'type': content['type'],
            'stem': content['stem'],
            'full_text': text,
            'options': [],
            'has_level2': False,  # 标记是否有二级题
            'images': [],
            'referenced_figures': [],  # 题干中引用的图表（用于语义规则）
            # 捕获创建时的背景（而不是finalize时的背景）
            'captured_background_text': self.active_background['text'],
            'captured_background_images': list(self.active_background['images'])
        }
        if images:
            self.current_level1['images'].extend(images)
        
        # 提取题干中引用的图表（语义规则核心）
        self.current_level1['referenced_figures'] = self._extract_figure_refs(text)
        
        # 重置局部背景，避免传播到后续题目
        self.active_background = {'text': '', 'images': []}
    
    def _handle_level2_question(self, content, text, para, images=None):
        """
        处理二级题目（子问题）
        这是独立的讲评单元，需要单独生成PPT页
        
        参数:
            content: 解析后的题目信息
            text: 原始文本
            para: 段落对象
            images: 当前段落的图片列表
        """
        if not self.current_section:
            return
        
        # 标记当前一级题有二级题
        if self.current_level1:
            self.current_level1['has_level2'] = True
        
        # 创建讲评单元
        question_unit = {
            'question_id': f"{self.current_level1['id']}-{content['id']}" if self.current_level1 else content['id'],
            'parent_stem': self.current_level1['full_text'] if self.current_level1 else None,
            'parent_stem_images': list(self.current_level1['images']) if self.current_level1 else [],  # 继承一级题的图片
            'stem': content['stem'],
            'score': content['score'],
            'question_type': content['type'],
            'options': [],
            'images': images or [],  # 二级题自己的图片
            'tables': [],
            'referenced_figures': self._extract_figure_refs(content['stem'])  # 提取题干引用
        }
        
        # 继承当前局部背景
        if self.active_background['text'] or self.active_background['images']:
            question_unit['scoped_background_text'] = self.active_background['text']
            question_unit['scoped_background_images'] = list(self.active_background['images'])

        self.question_units.append(question_unit)
        self.current_section['questions'].append(question_unit)
    
    def _handle_option(self, text, images=None):
        """
        处理选项
        将选项添加到最近的题目
        
        参数:
            text: 选项文本
        
        关键改进：
        - 拆分一行中的多个选项（如"①生产者减少 ②树苗成活 ③动植物占据新的生态位"）
        - 拆分一行中的多个字母选项（如"A．初生演替 次生演替 B．次生演替 初生演替"）
        """
        import re
        
        # 拆分多个编号选项（①②③④⑤⑥）
        # 匹配模式：①...②...③...
        option_number_pattern = r'([①②③④⑤⑥⑦⑧⑨⑩][^①②③④⑤⑥⑦⑧⑨⑩]*)'
        number_matches = re.findall(option_number_pattern, text)
        
        # 拆分多个字母选项（A/B/C/D）
        # 匹配模式：A．...B．...C．...或 A. ...B. ...C. ...
        option_letter_pattern = r'([A-D][.、．]\s*[^A-D]*?)(?=[A-D][.、．]|$)'
        letter_matches = re.findall(option_letter_pattern, text)
        
        # 选择合适的拆分结果
        options_to_add = []
        if len(number_matches) > 1:
            # 有多个编号选项
            options_to_add = [opt.strip() for opt in number_matches if opt.strip()]
        elif len(letter_matches) > 1:
            # 有多个字母选项
            options_to_add = [opt.strip() for opt in letter_matches if opt.strip()]
        else:
            # 单个选项
            options_to_add = [text]
        
        # 添加到最近的题目
        # 逻辑：
        # 1. 如果当前一级题有二级题（has_level2=True），添加到最后一个question_unit
        # 2. 否则添加到current_level1
        for option_text in options_to_add:
            if self.current_level1 and self.current_level1.get('has_level2') and self.question_units:
                # 有二级题，添加到最后一个二级题
                self.question_units[-1]['options'].append(option_text)
            elif self.current_level1:
                # 没有二级题，添加到一级题
                self.current_level1['options'].append(option_text)
            elif self.question_units:
                # 兜底：添加到最后一个question_unit
                self.question_units[-1]['options'].append(option_text)
        
        # 处理图片（如果有）
        if images:
            if self.question_units:
                self.question_units[-1].setdefault('images', []).extend(images)
            elif self.current_level1:
                self.current_level1.setdefault('images', []).extend(images)
    
    def _finalize_level1_question(self):
        """
        完成当前一级题的处理
        判断它是独立题目还是题干
        """
        if not self.current_level1:
            return
        
        # 如果没有二级题，说明一级题本身就是独立题目
        if not self.current_level1['has_level2']:
            question_unit = {
                'question_id': self.current_level1['id'],
                'parent_stem': None,
                'stem': self.current_level1['stem'],
                'score': self.current_level1['score'],
                'question_type': self.current_level1['type'],
                'options': self.current_level1['options'],
                'images': self.current_level1.get('images', []),
                'tables': [],
                'referenced_figures': self.current_level1.get('referenced_figures', [])  # 继承引用
            }
            # 使用创建时捕获的背景（而不是finalize时的背景）
            captured_bg_text = self.current_level1.get('captured_background_text', '')
            captured_bg_images = self.current_level1.get('captured_background_images', [])
            if captured_bg_text or captured_bg_images:
                question_unit['scoped_background_text'] = captured_bg_text
                question_unit['scoped_background_images'] = captured_bg_images
            self.question_units.append(question_unit)
            if self.current_section:
                self.current_section['questions'].append(question_unit)
        
        # 清空当前一级题
        self.current_level1 = None
    
    def _build_result(self):
        """
        构建最终结果
        整理数据结构，方便后续使用
        """
        # 为每个讲评单元分配顺序号
        for i, unit in enumerate(self.question_units):
            unit['order_index'] = i + 1
        
        # 【关键修复】语义规则：根据题干引用归属图表
        self._assign_figures_by_semantic_rule()
        
        # 识别题目组并复制背景（核心功能）
        self._process_question_groups()
        
        # 统计信息
        self.result['statistics'] = {
            'section_count': len(self.result['sections']),
            'question_count': len(self.question_units),
            'has_background': any(s['background_text'] for s in self.result['sections'])
        }

        # 构建图表语义编号映射，供前端直接使用
        # 形如 { "/abs/path/img_xxx.png": {"label": "图9", "kind": "图", "number": 9} }
        figure_map = {}
        for fig_key, fig_path in self.figure_pool.items():
            # 去除可能的后缀 _1 等
            base_key = fig_key.split('_')[0]
            kind = '图' if base_key.startswith('图') else '表'
            try:
                import re
                m = re.search(r'(\d+)', base_key)
                num = int(m.group(1)) if m else None
            except Exception:
                num = None
            figure_map[fig_path] = {
                'label': base_key,
                'kind': kind,
                'number': num
            }
        # 挂到统计信息里，避免变更DB结构
        self.result['statistics']['figure_map'] = figure_map
    
    def _assign_figures_by_semantic_rule(self):
        """
        图表归属：语义规则第一优先级 + 位置规则补充
        
        核心逻辑（按照用户最新要求修改）：
        1. **语义规则优先**：题干明确提到"图X"、"表X"，优先满足语义引用
        2. **位置规则补充**：没有语义引用的图表，使用位置距离分配
        3. **兜底规则**：任何未分配的图表，归入最后一个section的背景
        """
        print("\n" + "="*80)
        print("📊 图表归属 - 语义规则优先 + 位置补充")
        print("="*80)
        
        print(f"\n图表池: {len(self.figure_pool)} 个图表")
        for fig_key, fig_path in self.figure_pool.items():
            print(f"  {fig_key}: {os.path.basename(fig_path)}")
        
        assigned_figures = set()  # 记录已分配的图表
        
        # ========== 第一步：语义规则（优先）==========
        print(f"\n【步骤1】语义规则 - 根据题干明确引用分配图表")
        
        for fig_key, fig_path in self.figure_pool.items():
            # 查找所有引用了该图表的题目
            referenced_questions = []
            
            for question in self.question_units:
                stem = question.get('stem', '')
                refs = self._extract_figure_refs(stem)

                # 检查题干是否引用了该图表
                # 支持精确匹配和模糊匹配（处理编号误差）
                if self._fuzzy_match_figure_reference(fig_key, refs):
                    referenced_questions.append(question)
            
            # 如果有题目明确引用了该图表，优先分配
            if referenced_questions:
                print(f"  ✓ {fig_key} 被 {len(referenced_questions)} 个题目引用:")
                for q in referenced_questions:
                    q_id = q['question_id']
                    base_key = fig_key.split('_')[0]
                    if base_key.startswith('图'):
                        if fig_path not in q.get('images', []):
                            q.setdefault('images', []).append(fig_path)
                    else:
                        # '表'按共享背景归属
                        imgs = q.get('scoped_background_images', []) or []
                        if fig_path not in imgs:
                            imgs = imgs + [fig_path]
                        q['scoped_background_images'] = imgs
                    print(f"    → 题{q_id} (语义引用)")
                assigned_figures.add(fig_key)
        
        # ========== 第二步：位置规则（补充）==========
        print(f"\n【步骤2】位置规则 - 为未分配图表使用位置距离判断")
        
        unassigned_figures = set(self.figure_pool.keys()) - assigned_figures
        
        for fig_key in unassigned_figures:
            fig_path = self.figure_pool[fig_key]
            assigned = False
            
            # 使用位置映射
            if fig_path in self.figure_position_map:
                position_key = self.figure_position_map[fig_path]
                
                # 归属到题目
                if position_key.startswith('question_'):
                    q_id = position_key.replace('question_', '')
                    
                    # 【修复】检查后续题目是否更适合：
                    # 如果当前题目不包含图表关键词，但后一个题目包含，则跳过当前题目
                    current_q = None
                    next_q = None
                    q_index = -1
                    for i, question in enumerate(self.question_units):
                        if question['question_id'] == q_id:
                            current_q = question
                            q_index = i
                            if i + 1 < len(self.question_units):
                                next_q = self.question_units[i + 1]
                            break
                    
                    # 如果找到当前题目，检查是否应该跳过
                    if current_q and next_q:
                        current_stem = current_q.get('stem', '')
                        next_stem = next_q.get('stem', '')
                        # 如果当前题干以"据题意"等开头（引用前文），且下一题不是，则优先分配给下一题
                        if current_stem.startswith(('据题意', '根据', '分析')) and not next_stem.startswith(('据题意', '根据', '分析')):
                            # 尝试分配给下一题
                            if fig_path not in next_q.get('images', []):
                                next_q.setdefault('images', []).append(fig_path)
                                print(f"  ✓ {fig_key} → 题{next_q['question_id']} (位置距离，跳过引用前文的题{q_id})")
                                assigned = True
                                assigned_figures.add(fig_key)
                                continue
                    
                    # 正常分配给当前题目
                    if current_q:
                        if fig_path not in current_q.get('images', []):
                            current_q.setdefault('images', []).append(fig_path)
                            print(f"  ✓ {fig_key} → 题{q_id} (位置距离)")
                            assigned = True
                            assigned_figures.add(fig_key)
                
                # 归属到大题背景
                elif position_key.startswith('section_'):
                    sec_num = position_key.replace('section_', '')
                    for section in self.result['sections']:
                        if section['section_number'] == sec_num:
                            if fig_path not in section.get('background_images', []):
                                section.setdefault('background_images', []).append(fig_path)
                                print(f"  ✓ {fig_key} → 大题{sec_num}背景 (位置距离)")
                                assigned = True
                                assigned_figures.add(fig_key)
                            break
        
        # ========== 第三步：兜底规则 ==========
        print(f"\n【步骤3】兜底规则 - 处理剩余未分配图表")
        
        still_unassigned = set(self.figure_pool.keys()) - assigned_figures
        
        if still_unassigned and self.result['sections']:
            last_section = self.result['sections'][-1]
            for fig_key in still_unassigned:
                fig_path = self.figure_pool[fig_key]
                if fig_path not in last_section.get('background_images', []):
                    last_section.setdefault('background_images', []).append(fig_path)
                    print(f"  ⚠️  {fig_key} → 最后一个大题背景（兜底）")
        
        print(f"\n✓ 图表归属完成: {len(assigned_figures)}/{len(self.figure_pool)} 个图表已分配")
    
    def _process_question_groups(self):
        """
        识别题目组并将背景复制给组内所有题目
        
        核心逻辑：
        1. 遍历每个大题的所有题目
        2. 识别题组的开始：有scoped_background_text的题目
        3. 识别题组的成员：引用相同图表 或 连续的题目
        4. 将题组的共享背景（文本+图表）复制给所有成员
        5. 特殊处理：大题背景文本应该作为前几个题目的共享背景
        
        关键修复：
        - 确保题组的第一个题目也能获得完整的共享背景
        - 使用"复制"而不是"转移"，保证第一个题目保留自己的题目图片
        - 大题背景文本应该传播给前几个没有scoped_background的题目
        """
        print("\n【题目组识别与背景传播】")
        
        for section in self.result['sections']:
            section_num = section['section_number']
            questions = section['questions']
            if not questions:
                continue
            
            print(f"\n处理大题{section_num}（共{len(questions)}个题目）")
            
            # 特殊处理：大题背景文本应该作为前几个题目的共享背景
            section_bg_text = section.get('background_text', '')
            if section_bg_text:
                # 找到第一个有scoped_background_text的题目
                first_scoped_idx = None
                for i, q in enumerate(questions):
                    if q.get('scoped_background_text'):
                        first_scoped_idx = i
                        break
                
                # 将大题背景文本传播给前面的题目
                if first_scoped_idx is not None and first_scoped_idx > 0:
                    print(f"  发现大题背景文本，传播给前{first_scoped_idx}个题目")
                    # 收集共享背景图表：从前面题目的images中获取
                    shared_images = []
                    for i in range(first_scoped_idx):
                        q = questions[i]
                        if q.get('images'):
                            shared_images.extend(q['images'])
                    # 如果没有，从大题背景图片中获取
                    if not shared_images and section.get('background_images'):
                        shared_images = section['background_images'].copy()
                    
                    # 传播给所有前面的题目
                    for i in range(first_scoped_idx):
                        q = questions[i]
                        if not q.get('scoped_background_text'):
                            q['scoped_background_text'] = section_bg_text
                            q['scoped_background_images'] = shared_images.copy() if shared_images else []
                            print(f"    → 题{q['question_id']}: 使用大题背景文本（{len(shared_images)}张图表）")
                elif first_scoped_idx is None:
                    # 所有题目都没有scoped_background_text，将大题背景传播给所有题目
                    print(f"  发现大题背景文本，传播给所有{len(questions)}个题目")
                    # 收集共享背景图表
                    shared_images = []
                    for q in questions:
                        if q.get('images'):
                            shared_images.extend(q['images'])
                    if not shared_images and section.get('background_images'):
                        shared_images = section['background_images'].copy()
                    
                    for q in questions:
                        if not q.get('scoped_background_text'):
                            q['scoped_background_text'] = section_bg_text
                            q['scoped_background_images'] = shared_images.copy() if shared_images else []
                            print(f"    → 题{q['question_id']}: 使用大题背景文本（{len(shared_images)}张图表）")
            
            # 第一步：识别所有题组
            groups = []  # 每个元素是一个题组：{'start_idx': 0, 'members': [0,1,2], 'bg_text': '...', 'bg_images': [...]}
            current_group = None
            
            for i, question in enumerate(questions):
                q_id = question['question_id']
                
                # 检查是否是新题组的开始
                if question.get('scoped_background_text'):
                    bg_text = question['scoped_background_text']
                    stem = question.get('stem', '')
                    stem_refs = self._extract_figure_refs(stem)
                    
                    # 判断是新组还是属于前一个组
                    # 优先级1：检查是否引用了前一个组的图表（引用优先）
                    if current_group and stem_refs & current_group['refs']:
                        # 引用了前一个组的图表，应该加入前一个组
                        current_group['members'].append(i)
                        print(f"  题{q_id}: 加入当前组（引用: {stem_refs & current_group['refs']}）")
                        # 不更新bg_text，保持使用第一个题目的背景文本
                    # 优先级2：检查背景文本是否相同
                    elif current_group and current_group['bg_text'] == bg_text:
                        # 背景文本相同，属于前一个组
                        current_group['members'].append(i)
                        print(f"  题{q_id}: 加入当前组（背景文本相同）")
                    else:
                        # 新组开始
                        current_group = {
                            'start_idx': i,
                            'members': [i],
                            'bg_text': bg_text,
                            'bg_images': [],
                            'refs': set()  # 该组引用的图表
                        }
                        groups.append(current_group)
                        
                        # 提取该组引用的图表
                        current_group['refs'] = self._extract_figure_refs(bg_text)
                        current_group['refs'].update(stem_refs)
                        
                        print(f"  题{q_id}: 新题组开始（引用: {current_group['refs']}）")
                
                elif current_group:
                    # 检查是否属于当前组
                    stem = question.get('stem', '')
                    stem_refs = self._extract_figure_refs(stem)
                    
                    # 条件1：引用了当前组的图表
                    if stem_refs & current_group['refs']:
                        current_group['members'].append(i)
                        print(f"  题{q_id}: 加入当前组（引用: {stem_refs & current_group['refs']}）")
                    # 条件2：紧邻的题目（连续性）
                    elif i > 0 and (i - 1) in current_group['members']:
                        current_group['members'].append(i)
                        print(f"  题{q_id}: 加入当前组（连续题目）")
                    else:
                        # 不属于当前组，当前组结束
                        print(f"  题{q_id}: 不属于当前组")
                        current_group = None
            
            # 第二步：为每个题组收集共享背景图表
            # 关键判断：只有当题组的背景文本中明确提到图表，或多个成员引用相同图表时，才设置共享背景图表
            for group in groups:
                start_idx = group['start_idx']
                first_q = questions[start_idx]
                bg_text = group['bg_text']
                
                # 判断1：背景文本中是否明确提到图表（如"如图X所示"）
                bg_refs = self._extract_figure_refs(bg_text)
                
                # 判断2：统计题组成员引用的图表
                ref_count = {}
                for member_idx in group['members']:
                    member_q = questions[member_idx]
                    stem = member_q.get('stem', '')
                    refs = self._extract_figure_refs(stem)
                    for ref in refs:
                        ref_count[ref] = ref_count.get(ref, 0) + 1
                
                # 找出被至少2个成员引用的图表（仅对多成员组有意义）
                shared_refs = {ref for ref, count in ref_count.items() if count >= 2} if len(group['members']) > 1 else set()
                # 记录到group，供后续复制判定
                group['shared_refs'] = shared_refs
                
                # 判断3：对于单成员组，如果第一个题目有images，也应该设置为共享背景图表
                first_q_has_images = bool(first_q.get('images', []))
                
                # 如果背景文本中提到图表，或有共享引用的图表，或单成员组有图片，则设置共享背景图表
                if bg_refs or shared_refs or (len(group['members']) == 1 and first_q_has_images):
                    # 优先：将语义引用映射为真实路径
                    mapped_images = []
                    if bg_refs or shared_refs:
                        want_refs = set(bg_refs) | set(shared_refs)
                        for key, path in self.figure_pool.items():
                            base_key = key.split('_')[0]
                            if base_key in want_refs and path not in mapped_images:
                                mapped_images.append(path)
                    
                    # 回退1：按大题内出现顺序映射“表N/图N”（当 figure_pool 缺少相应键时）
                    if (bg_refs or shared_refs):
                        want_refs = list(set(bg_refs) | set(shared_refs))
                        # 预构建当前大题内的表/图顺序列表（保持插入顺序）
                        section_key = f"section_{section_num}"
                        section_tables = [p for k, p in self.figure_pool.items() if k.split('_')[0].startswith('表') and self.figure_position_map.get(p) == section_key]
                        section_figs = [p for k, p in self.figure_pool.items() if k.split('_')[0].startswith('图') and self.figure_position_map.get(p) == section_key]
                        import re
                        for ref in want_refs:
                            if any((self.figure_pool.get(ref) == x) for x in []):
                                # 已有精确映射时跳过
                                continue
                            m = re.search(r'([图表])\s*(\d+)', ref)
                            if not m:
                                continue
                            kind, num = m.group(1), int(m.group(2))
                            if kind == '表' and 1 <= num <= len(section_tables):
                                candidate = section_tables[num - 1]
                                if candidate not in mapped_images:
                                    mapped_images.append(candidate)
                            if kind == '图' and 1 <= num <= len(section_figs):
                                candidate = section_figs[num - 1]
                                if candidate not in mapped_images:
                                    mapped_images.append(candidate)
                    
                    # 其次：从第一个题目的images中获取
                    if not mapped_images:
                        first_q_images = first_q.get('images', [])
                        if first_q_images:
                            mapped_images = first_q_images.copy()
                            reason = f"背景引用{bg_refs}或共享引用{shared_refs}" if (bg_refs or shared_refs) else "单成员组有图片"
                            print(f"  题组[题{first_q['question_id']}开始]: {reason}，从第一个题目获取{len(first_q_images)}张共享背景图")
                    # 如果第一个题目没有图片，从前一个题目获取
                    if not mapped_images and start_idx > 0:
                        prev_q = questions[start_idx - 1]
                        prev_images = prev_q.get('images', [])
                        if prev_images:
                            mapped_images = prev_images.copy()
                            print(f"  题组[题{first_q['question_id']}开始]: 从前一个题目获取{len(prev_images)}张共享背景图")
                    # 如果还是没有，从题组成员的images中收集
                    if not mapped_images:
                        for member_idx in group['members']:
                            member_q = questions[member_idx]
                            member_images = member_q.get('images', [])
                            if member_images:
                                mapped_images = member_images.copy()
                                print(f"  题组[题{member_q['question_id']}开始]: 从题{member_q['question_id']}获取{len(member_images)}张共享背景图")
                                break
                    group['bg_images'] = mapped_images
            
            # 第三步：将共享背景传播给题组的所有成员
            for group in groups:
                bg_text = group['bg_text']
                bg_images = group['bg_images']
                
                for i, member_idx in enumerate(group['members']):
                    q = questions[member_idx]
                    q_id = q['question_id']
                    
                    # 设置共享背景文本
                    q['scoped_background_text'] = bg_text
                    
                    # 特殊处理：对于题组的第一个题目，如果题干不包含背景文本，则将背景文本作为题干的前缀
                    # 这样可以处理题28这种情况：背景文本既是共享背景，也是题干的一部分
                    if i == 0 and bg_text and len(bg_text) > 30:
                        current_stem = q.get('stem', '')
                        # 检查题干是否已经包含背景文本（避免重复）
                        if bg_text not in current_stem and current_stem not in bg_text:
                            # 检查题干是否很短（如"从下列①~⑤中选择..."），这种情况需要补充背景
                            if len(current_stem) < 80 or current_stem.startswith(('从下列', '选择', '据', '实验')):
                                # 将背景文本作为题干的前缀
                                q['stem'] = bg_text + current_stem
                                print(f"    → 题{q_id}: 背景文本已作为题干前缀")
                    
                    # 设置共享背景图表
                    q['scoped_background_images'] = bg_images.copy()
                    
                    print(f"  ✓ 题{q_id}: 已设置共享背景（文本✓, {len(bg_images)}张图表）")
            
            # 第四步：特殊处理 - 根据题干内容判断是否需要将共享背景图表复制为题目图片
            # 规则：
            # 1. 只复制“图”类，不复制“表”类
            # 2. 组首题：若存在图类共享图且本题无题图，则复制
            # 3. 非首题：题干需含“如图/见图/图”或含测量类关键词且组背景含图
            for group in groups:
                if not group['members']:
                    continue
                
                group_bg_images = group.get('bg_images', [])
                if not group_bg_images:
                    continue
                
                def _path_kind(p):
                    for k, v in self.figure_pool.items():
                        if v == p:
                            base_k = k.split('_')[0]
                            return '图' if base_k.startswith('图') else '表'
                    return None
                figure_only_group = [p for p in group_bg_images if _path_kind(p) == '图']
                if not figure_only_group:
                    continue
                
                # 组背景是否含图引用
                bg_has_fig_ref = False
                try:
                    if group.get('bg_text') and self._extract_figure_refs(group.get('bg_text')):
                        bg_has_fig_ref = True
                    if any('图' in (group.get('bg_text') or '')):
                        bg_has_fig_ref = True
                except Exception:
                    pass
                
                measurement_keywords = ['含量','速率','表达量','曲线','柱状','条带','泳道','趋势','示意','图像','图示','步骤','流程','反应器']
                narrative_blockers = ['阐述','简述','解释','分析','说明','推测','评价','比较','判断','指出','写出','列出']
                directive_blockers = ['排序','依次']
                
                first_idx = group['members'][0]
                for member_idx in group['members']:
                    question = questions[member_idx]
                    q_id = question['question_id']
                    q_images = question.get('images', [])
                    if q_images:
                        continue
                    stem = (question.get('stem', '') or '').strip()
                    
                    should_copy = False
                    if member_idx == first_idx:
                        should_copy = True
                    else:
                        # 显式图词优先
                        if any(tok in stem for tok in ['如图','见图','图']):
                            should_copy = True
                        # 单图广播：组内只有1张“图”，且背景/成员存在图引用
                        elif len(figure_only_group) == 1 and (bg_has_fig_ref or group.get('shared_refs')):
                            should_copy = True
                        # 测量/流程类关键词配合组背景含图
                        elif bg_has_fig_ref and any(kw in stem for kw in measurement_keywords):
                            should_copy = True
                        # 叙述/指令型题干：不复制
                        if any(stem.startswith(b) for b in narrative_blockers) or any(b in stem for b in directive_blockers):
                            should_copy = False
                    
                    if should_copy:
                        question['images'] = figure_only_group.copy()
                        print(f"  → 题{q_id}: 将共享背景‘图’复制为题目图片（{len(figure_only_group)}张）")
    
    def _extract_figure_refs(self, text):
        """
        从文本中提取图表引用（如"图1"、"表2"、"图 3"）

        返回:
            set: 图表引用的集合，如 {"图1", "图2", "表1"}
        """
        import re
        refs = set()

        # 匹配 "图1"、"图 1"、"图1"、"表1"、"表 1" 等
        patterns = [
            r'图\s*(\d+)',  # 图1, 图 1
            r'表\s*(\d+)',  # 表1, 表 1
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for num in matches:
                if '图' in pattern:
                    refs.add(f'图{num}')
                else:
                    refs.add(f'表{num}')

        return refs

    def _fuzzy_match_figure_reference(self, fig_key, text_refs):
        """
        模糊匹配图表引用
        处理编号相近、格式变体等情况

        参数:
            fig_key: 图表池中的键（如"图1"、"表2"）
            text_refs: 文本中提取的引用集合（如{"图1", "表2"}）
        返回:
            bool: 是否匹配
        """
        import re

        # 精确匹配优先
        if fig_key in text_refs:
            return True

        # 提取fig_key中的编号和类型
        match = re.match(r'([图表])(\d+)', fig_key)
        if not match:
            return False

        fig_type = match.group(1)  # '图' 或 '表'
        fig_num = match.group(2)   # 编号

        # 模糊匹配：允许±1的编号误差（处理OCR错误或人工录入错误）
        for ref in text_refs:
            ref_match = re.match(r'([图表])(\d+)', ref)
            if ref_match:
                ref_type = ref_match.group(1)
                ref_num = ref_match.group(2)

                # 类型必须一致
                if ref_type == fig_type:
                    # 编号允许±1误差
                    if abs(int(fig_num) - int(ref_num)) <= 1:
                        return True

        return False
    
    def _classify_image_as_table_or_figure(self, img_path, context_text):
        """
        智能分类图片为表格或图片
        通过上下文关键词判断图片是否应被识别为表格

        参数:
            img_path: 图片路径
            context_text: 上下文文本
        返回:
            str: 'table' 或 'figure'
        """
        # 如果文件名包含table，优先判定为表格
        filename = os.path.basename(img_path)
        if 'table' in filename.lower():
            return 'table'

        # 如果上下文中有明确的"表"字样，判定为表格
        if context_text and '表' in context_text:
            # 排除误判：如"表现"、"表示"等非表格含义
            table_keywords = ['表1', '表2', '表3', '表4', '表5', '见表', '如表', '下表', '上表',
                            '数据', '统计', '对比', '组别', '样本', '实验组', '对照组']
            if any(kw in context_text for kw in table_keywords):
                return 'table'

        # 默认判定为图片
        return 'figure'

    def _add_to_figure_pool(self, img_path, context_text=''):
        """
        将图表添加到图表池

        参数:
            img_path: 图片路径
            context_text: 上下文文本，用于推断图表编号
        """
        import re

        # 检查是否已经在池中
        if any(img_path == path for path in self.figure_pool.values()):
            return

        filename = os.path.basename(img_path)
        fig_key = None

        # 【优先】方法1：从上下文文本中提取语义编号（如"图1"、"表2"）
        if context_text:
            # 查找"图X"或"表X"
            for pattern in [r'图\s*(\d+)', r'表\s*(\d+)']:
                match = re.search(pattern, context_text)
                if match:
                    num = match.group(1)
                    prefix = '图' if '图' in pattern else '表'
                    fig_key = f'{prefix}{num}'
                    break

        # 方法1.5：如果上下文没找到，扩大搜索范围到当前大题的所有文本
        if not fig_key and self.current_section:
            # 收集当前section的所有已处理文本
            section_text = ''
            if self.current_section.get('background_text'):
                section_text += self.current_section['background_text']
            for q in self.current_section.get('questions', []):
                if q.get('stem'):
                    section_text += ' ' + q['stem']

            # 在section文本中搜索表格引用
            if section_text:
                for pattern in [r'表\s*(\d+)', r'图\s*(\d+)']:
                    matches = re.findall(pattern, section_text)
                    if matches:
                        # 取最小的编号（通常是首次出现）
                        min_num = min([int(m) for m in matches])
                        prefix = '表' if '表' in pattern else '图'
                        # 检查这个编号是否已经在池中
                        potential_key = f'{prefix}{min_num}'
                        if potential_key not in self.figure_pool:
                            fig_key = potential_key
                            break

        # 方法2：智能分类 + 自动递增编号
        if not fig_key:
            # 使用智能分类判断是表格还是图片
            classification = self._classify_image_as_table_or_figure(img_path, context_text)

            if classification == 'table':
                # 表格使用自动递增编号
                existing_table_nums = []
                for key in self.figure_pool.keys():
                    if key.startswith('表'):
                        num_match = re.search(r'\d+', key)
                        if num_match:
                            existing_table_nums.append(int(num_match.group()))
                next_num = max(existing_table_nums) + 1 if existing_table_nums else 1
                fig_key = f'表{next_num}'
            else:
                # 图片使用自动递增编号
                existing_img_nums = []
                for key in self.figure_pool.keys():
                    if key.startswith('图'):
                        num_match = re.search(r'\d+', key)
                        if num_match:
                            existing_img_nums.append(int(num_match.group()))
                next_num = max(existing_img_nums) + 1 if existing_img_nums else 1
                fig_key = f'图{next_num}'

        # 避免键冲突
        if fig_key in self.figure_pool:
            # 如果键已存在，添加后缀
            suffix = 1
            while f'{fig_key}_{suffix}' in self.figure_pool:
                suffix += 1
            fig_key = f'{fig_key}_{suffix}'

        self.figure_pool[fig_key] = img_path

    # ---------------------------------------------------------------------
    # 图片提取
    # ---------------------------------------------------------------------
    def _extract_images_from_paragraph(self, paragraph):
        """
        从段落中提取图片并保存到本地，返回图片路径列表。
        支持：内联图片、浮动图片、文本框中的图片等多种形式。
        """
        try:
            image_paths = []
            
            # 方法1：提取内联图片（inline drawings中的blip）
            blips = paragraph._p.xpath('.//*[local-name()="blip"]')
            for blip in blips:
                rId = blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                if rId:
                    img_path = self._save_image_from_rid(rId, paragraph.part)
                    if img_path:
                        image_paths.append(img_path)
            
            # 方法2：提取浮动图片（anchor中的图片）
            # 某些图片可能在w:drawing/wp:anchor中
            # 使用.//*[local-name()="drawing"]避免命名空间问题
            drawing_elements = paragraph._p.xpath('.//*[local-name()="drawing"]')
            for drawing in drawing_elements:
                anchor_blips = drawing.xpath('.//*[local-name()="anchor"]//*[local-name()="blip"]')
                for blip in anchor_blips:
                    rId = blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                    if rId:
                        img_path = self._save_image_from_rid(rId, paragraph.part)
                        if img_path and img_path not in image_paths:
                            image_paths.append(img_path)
            
            # 方法3：提取v:imagedata（旧版Word/VML格式）
            imagedatas = paragraph._p.xpath('.//*[local-name()="imagedata"]')
            for imagedata in imagedatas:
                rId = imagedata.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
                if rId:
                    img_path = self._save_image_from_rid(rId, paragraph.part)
                    if img_path and img_path not in image_paths:
                        image_paths.append(img_path)

            return image_paths
        except Exception as e:
            print(f"  ⚠ 图片提取出错: {e}")
            return []
    
    def _save_image_from_rid(self, rId, document_part):
        """
        根据关系ID保存图片
        
        参数:
            rId: 关系ID
            document_part: 文档部分
        返回:
            str: 保存的图片路径，失败返回None
        """
        try:
            # 从文档部件关系中获取图片
            image_part = document_part.related_parts.get(rId)
            if not image_part:
                return None
            
            # 推断扩展名
            content_type = getattr(image_part, 'content_type', '')
            ext = 'png'
            if 'jpeg' in content_type or 'jpg' in content_type:
                ext = 'jpg'
            elif 'png' in content_type:
                ext = 'png'
            elif 'gif' in content_type:
                ext = 'gif'
            elif 'bmp' in content_type:
                ext = 'bmp'
            elif 'wmf' in content_type or 'emf' in content_type:
                # 矢量图先按原格式落盘，后续前端无法直接显示时再考虑转换
                ext = 'emf' if 'emf' in content_type else 'wmf'
            
            # 生成文件名并保存
            self._image_counter += 1
            filename = f"img_{uuid4().hex}_{self._image_counter}.{ext}"
            save_path = os.path.join(self.image_dir, filename)
            with open(save_path, 'wb') as f:
                f.write(image_part.blob)
            
            # 检查图片大小，过滤掉无效的小图标
            try:
                size = os.path.getsize(save_path)
                # 过滤掉小于5KB的图片（通常是无效的小图标）
                MIN_IMAGE_SIZE = 5120  # 5KB
                if size < MIN_IMAGE_SIZE:
                    print(f"  ⚠️  跳过无效小图片: {os.path.basename(save_path)} ({size} bytes < 5KB)")
                    os.remove(save_path)  # 删除无效图片
                    return None
                print(f"  ↳ 保存图片: {os.path.basename(save_path)} ({content_type}, {size} bytes)")
            except Exception:
                pass

            return save_path
        except Exception as e:
            return None

    def _set_active_background(self, text, images=None):
        """设置或追加局部共享背景，将影响随后出现的题目，直到遇到新大题或新的背景段覆盖。"""
        if not text:
            return
        if self.active_background['text']:
            self.active_background['text'] += '\n' + text
        else:
            self.active_background['text'] = text
        if images:
            self.active_background['images'].extend(images)


# ============================================
# 辅助函数
# ============================================
def parse_word_document(docx_path):
    """
    便捷函数：解析Word文档
    
    参数:
        docx_path: Word文档路径
    返回:
        dict: 解析后的结构化数据
    """
    parser = WordParser(docx_path)
    return parser.parse()

