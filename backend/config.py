# -*- coding: utf-8 -*-
"""
后端配置与解析正则
"""

import os
from pptx.util import Cm, Pt

# 根目录（word2ppt_system）
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 目录设置
UPLOAD_FOLDER = os.path.join(ROOT_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(ROOT_DIR, 'outputs')
IMAGE_DIR = os.path.join(UPLOAD_FOLDER, 'parsed_images')
UPLOAD_DIR = UPLOAD_FOLDER  # 兼容旧命名

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(IMAGE_DIR, exist_ok=True)

# Flask / SQLAlchemy
DB_PATH = os.path.join(ROOT_DIR, 'database', 'word2ppt.db')
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + DB_PATH
SQLALCHEMY_TRACK_MODIFICATIONS = False
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB

# 上传限制
ALLOWED_EXTENSIONS = {'docx'}

# 试卷标题关键词与注意事项关键词
TITLE_KEYWORDS = ['试卷', '测试', '考试', '模拟', '学年', '学期']
NOTICE_KEYWORDS = ['注意事项', '答题须知', '说明：', '温馨提示']

# 解析正则表达式
REGEX_PATTERNS = {
    # 大题标题（支持多种格式）
    # 保留原pattern用于兼容性
    'section': r'^[一二三四五六七八九十]+、',

    # 大题标题多模式（按优先级排序）
    'section_patterns': [
        # 格式1：一、东北虎豹国家公园（18分）
        r'^([一二三四五六七八九十]+)[、．.]\s*(.+)',
        # 格式2：（一）东北虎豹国家公园（18分）
        r'^[（(]([一二三四五六七八九十]+)[）)]\s*(.+)',
        # 格式3：1、东北虎豹国家公园（18分）（限制为1-10，避免匹配题号）
        # 要求标题长度>10且不包含"考试"、"答题"等说明性关键词
        r'^([1-9]|10)[、．.]\s*(?![（(])(.{10,})',
        # 格式4：第一题、东北虎豹国家公园（18分）
        r'^第([一二三四五六七八九十]+)[题部分章节][、．.]?\s*(.+)',
        # 格式5：一 东北虎豹国家公园（18分）（无标点分隔，要求后面文字较长）
        r'^([一二三四五六七八九十]+)\s+(.{10,})',
    ],

    # 说明性段落关键词（不应被识别为大题）
    'instruction_keywords': ['考试', '答题', '注意事项', '试卷', '选择', '填涂', '作答', '单选', '多选', '编号选填', '正确答案', '"指'],

    # 题干特征关键词（用于区分题干和大题标题）
    # 包含这些特征的段落应被识别为题干，而非大题标题
    'question_stem_markers': ['______', '____', '表示为', '算式', '原理是', '过程中', '结果是', '正确的是', '下列', '关于', '根据', '如图', '如表'],

    # 一级题号（1. / 1、 / 1．）
    'question_level1': r'^(\d+)[.、．]',

    # 二级题号（（1）/ (1)）
    'question_level2': r'^[（(]\d+[）)]',

    # 选项（A. / A． / A、）
    'option_letter': r'^[A-Da-d][.、．]',

    # 编号选项（①②③...）
    'option_number': r'^[①②③④⑤⑥⑦⑧⑨⑩]',

    # 分值（18分 / 2 分）
    'score': r'(\d+)\s*分',

    # 题型（（单选）/（多选）/（编号选填）等）
    'question_type': r'（(单选|多选|编号选填|判断|填空|简答|综合)）',
}

# PPT渲染配置
PPT_CONFIG = {
    'slide_width': Cm(25.4),   # 16:9 -> 25.4cm x 14.29cm （常用）
    'slide_height': Cm(14.29),
    'fonts': {
        'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},  # 标题（白色）
        'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},  # 背景文字（灰色）
        'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},  # 题组标题
        'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (230, 126, 34)},   # 分值题型（主题橙色）
        'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (68, 68, 68)},     # 题干（深棕灰加粗）
        'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (85, 85, 85)},     # 选项（深灰）
    },
    'colors': {
        'title_bg': (230, 126, 34),  # 优雅橙
        'title_bg_gradient': (241, 148, 138),  # 渐变橙
        'background_label': (230, 126, 34),  # 主题橙色
        'divider': (230, 200, 180),  # 淡橙色分割线
        'page_background': (253, 250, 246),  # 米白背景
    },
    # 动态布局压缩配置
    'layout_compression': {
        'enabled': True,  # 启用自适应压缩
        'max_content_height': Cm(13.5),  # 最大内容高度（留0.79cm底边距）
        'thresholds': {
            'normal': Cm(11.0),      # <11cm 正常模式
            'compressed': Cm(12.5),  # 11-12.5cm 压缩模式
            'deep': Cm(13.5),        # >12.5cm 深度压缩模式
        },
        'modes': {
            'normal': {
                'font_scale': 1.0,      # 字体比例
                'image_scale': 1.0,     # 图片比例
                'spacing_scale': 1.0,   # 间距比例
            },
            'compressed': {
                'font_scale': 0.80,     # 字体缩小20%
                'image_scale': 0.70,    # 图片缩小30%
                'spacing_scale': 0.65,  # 间距缩小35%
            },
            'deep': {
                'font_scale': 0.65,     # 字体缩小35%
                'image_scale': 0.55,    # 图片缩小45%
                'spacing_scale': 0.45,  # 间距缩小55%
            }
        }
    },

    # 两列自适应布局配置
    'column_layout': {
        'enabled': True,  # 启用两列布局
        'always_use': True,  # 始终使用两列布局（统一样式）
        'left_column_width_ratio': 0.35,  # 左列宽度占比（放图片）
        'right_column_width_ratio': 0.62,  # 右列宽度占比（放文字）
        'column_gap': Cm(0.5),  # 列间距（增加到0.5cm，更有呼吸感）
        'sidebar_vertical_center': True,  # 侧边栏图片垂直居中
        'sidebar_top_margin': Cm(2.0),  # 侧边栏顶部留白（不顶着标题）
        'image_sidebar': {
            'max_images': 3,  # 侧边栏最多显示图片数（减少到3张，避免拥挤）
            'image_height': Cm(4.5),  # 单张图片高度（增大到4.5cm）
            'image_gap': Cm(0.6),  # 图片间距（增加到0.6cm）
            'keep_aspect_ratio': True,  # 保持图片宽高比
        },
        'default_placeholder': {
            'enabled': True,  # 启用默认占位图
            'type': 'gradient',  # gradient(渐变) | logo(logo图) | theme(主题图)
            'height': Cm(7.0),  # 占位图高度（增大到7cm）
            'color_start': (255, 200, 124),  # 渐变起始色（淡橙色）
            'color_end': (255, 224, 178),  # 渐变结束色（更淡的橙色）
            'opacity': 0.15,  # 透明度（稍微明显一点）
        },
        # 美化配置
        'visual_enhancements': {
            'enabled': True,  # 启用视觉美化
            'page_background': {
                'enabled': True,  # 整页背景
                'color': (253, 250, 246),  # 米白背景
            },
            'sidebar_background': {
                'enabled': True,  # 左侧列背景（白色卡片）
                'color': (255, 255, 255),  # 白色
                'opacity': 0.95,  # 半透明
                'shadow': True,  # 添加阴影
            },
            'content_card': {
                'enabled': False,  # 暂不启用内容卡片
                'background_color': (255, 255, 255),  # 白色背景
                'border_color': (220, 220, 220),  # 边框颜色
                'border_width': Pt(0.5),  # 边框宽度
                'corner_radius': Cm(0.2),  # 圆角半径
                'shadow': True,  # 阴影效果
            },
            'accent_line': {
                'enabled': True,  # 装饰线
                'color': (230, 126, 34),  # 优雅橙色
                'width': Pt(3),  # 线宽（稍粗一点）
                'position': 'left',  # 位置：left右侧内容左边 | top标题下方
            }
        }
    }
}

# 文档渲染兜底配置（默认关闭依赖 soffice 的渲染）
RENDER_CONFIG = {
    'mode': 'off',  # 'off' | 'png'
    'placeholder_text': '[图表占位]'
}


