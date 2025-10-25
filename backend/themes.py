# -*- coding: utf-8 -*-
"""
PPT主题配色方案
支持多套预设主题，用户可以通过API选择
"""

from pptx.util import Cm, Pt

# 定义所有主题配色方案
PPT_THEMES = {
    "elegant_orange": {
        "name": "优雅橙",
        "description": "温暖优雅的橙色主题，适合教育、培训场景",
        "preview_colors": ["#E67E22", "#F19486", "#FDFAF6"],
        "fonts": {
            'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},
            'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},
            'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},
            'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (230, 126, 34)},
            'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (68, 68, 68)},
            'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (85, 85, 85)},
        },
        "colors": {
            'title_bg': (230, 126, 34),
            'title_bg_gradient': (241, 148, 138),
            'background_label': (230, 126, 34),
            'divider': (230, 200, 180),
            'page_background': (253, 250, 246),
        },
        "visual_enhancements": {
            'page_background': {
                'enabled': True,
                'color': (253, 250, 246),
            },
            'sidebar_background': {
                'enabled': True,
                'color': (255, 255, 255),
                'opacity': 0.95,
                'shadow': True,
            },
            'accent_line': {
                'enabled': True,
                'color': (230, 126, 34),
                'width': Pt(3),
                'position': 'left',
            }
        },
        "default_placeholder": {
            'enabled': True,
            'type': 'gradient',
            'height': Cm(7.0),
            'color_start': (255, 200, 124),
            'color_end': (255, 224, 178),
            'opacity': 0.15,
        }
    },

    "business_blue": {
        "name": "商务蓝",
        "description": "专业沉稳的蓝色主题，适合商务汇报",
        "preview_colors": ["#2980B9", "#3498DB", "#ECF0F1"],
        "fonts": {
            'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},
            'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},
            'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},
            'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (41, 128, 185)},
            'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (44, 62, 80)},
            'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (52, 73, 94)},
        },
        "colors": {
            'title_bg': (41, 128, 185),
            'title_bg_gradient': (52, 152, 219),
            'background_label': (52, 152, 219),
            'divider': (189, 195, 199),
            'page_background': (236, 240, 241),
        },
        "visual_enhancements": {
            'page_background': {
                'enabled': True,
                'color': (236, 240, 241),
            },
            'sidebar_background': {
                'enabled': True,
                'color': (255, 255, 255),
                'opacity': 0.95,
                'shadow': True,
            },
            'accent_line': {
                'enabled': True,
                'color': (52, 152, 219),
                'width': Pt(3),
                'position': 'left',
            }
        },
        "default_placeholder": {
            'enabled': True,
            'type': 'gradient',
            'height': Cm(7.0),
            'color_start': (174, 214, 241),
            'color_end': (210, 231, 244),
            'opacity': 0.15,
        }
    },

    "modern_purple": {
        "name": "现代紫",
        "description": "时尚现代的紫色主题，适合创意展示",
        "preview_colors": ["#8E44AD", "#9B59B6", "#FAF9FC"],
        "fonts": {
            'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},
            'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},
            'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},
            'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (142, 68, 173)},
            'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (52, 73, 94)},
            'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (74, 84, 104)},
        },
        "colors": {
            'title_bg': (142, 68, 173),
            'title_bg_gradient': (155, 89, 182),
            'background_label': (155, 89, 182),
            'divider': (217, 204, 227),
            'page_background': (250, 249, 252),
        },
        "visual_enhancements": {
            'page_background': {
                'enabled': True,
                'color': (250, 249, 252),
            },
            'sidebar_background': {
                'enabled': True,
                'color': (255, 255, 255),
                'opacity': 0.95,
                'shadow': True,
            },
            'accent_line': {
                'enabled': True,
                'color': (155, 89, 182),
                'width': Pt(3),
                'position': 'left',
            }
        },
        "default_placeholder": {
            'enabled': True,
            'type': 'gradient',
            'height': Cm(7.0),
            'color_start': (214, 193, 224),
            'color_end': (232, 222, 238),
            'opacity': 0.15,
        }
    },

    "fresh_green": {
        "name": "清新绿",
        "description": "清新自然的绿色主题，适合环保、健康主题",
        "preview_colors": ["#16A085", "#1ABC9C", "#F0F9F7"],
        "fonts": {
            'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},
            'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},
            'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},
            'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (22, 160, 133)},
            'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (39, 55, 70)},
            'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (58, 83, 105)},
        },
        "colors": {
            'title_bg': (22, 160, 133),
            'title_bg_gradient': (26, 188, 156),
            'background_label': (26, 188, 156),
            'divider': (162, 217, 206),
            'page_background': (240, 249, 247),
        },
        "visual_enhancements": {
            'page_background': {
                'enabled': True,
                'color': (240, 249, 247),
            },
            'sidebar_background': {
                'enabled': True,
                'color': (255, 255, 255),
                'opacity': 0.95,
                'shadow': True,
            },
            'accent_line': {
                'enabled': True,
                'color': (26, 188, 156),
                'width': Pt(3),
                'position': 'left',
            }
        },
        "default_placeholder": {
            'enabled': True,
            'type': 'gradient',
            'height': Cm(7.0),
            'color_start': (178, 235, 222),
            'color_end': (212, 243, 237),
            'opacity': 0.15,
        }
    },

    "classic_red": {
        "name": "经典红",
        "description": "喜庆大气的红色主题，适合重要场合",
        "preview_colors": ["#C0392B", "#E74C3C", "#FDF6F5"],
        "fonts": {
            'title':        {'name': 'Microsoft YaHei', 'size': 14, 'bold': True,  'color': (255, 255, 255)},
            'background':   {'name': 'Microsoft YaHei', 'size': 10, 'bold': False, 'color': (120, 120, 120)},
            'parent_stem':  {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (100, 100, 100)},
            'metadata':     {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (192, 57, 43)},
            'question':     {'name': 'Microsoft YaHei', 'size': 13, 'bold': True,  'color': (44, 44, 44)},
            'option':       {'name': 'Microsoft YaHei', 'size': 11, 'bold': False, 'color': (68, 68, 68)},
        },
        "colors": {
            'title_bg': (192, 57, 43),
            'title_bg_gradient': (231, 76, 60),
            'background_label': (231, 76, 60),
            'divider': (236, 189, 185),
            'page_background': (253, 246, 245),
        },
        "visual_enhancements": {
            'page_background': {
                'enabled': True,
                'color': (253, 246, 245),
            },
            'sidebar_background': {
                'enabled': True,
                'color': (255, 255, 255),
                'opacity': 0.95,
                'shadow': True,
            },
            'accent_line': {
                'enabled': True,
                'color': (231, 76, 60),
                'width': Pt(3),
                'position': 'left',
            }
        },
        "default_placeholder": {
            'enabled': True,
            'type': 'gradient',
            'height': Cm(7.0),
            'color_start': (245, 183, 177),
            'color_end': (250, 215, 212),
            'opacity': 0.15,
        }
    },
}

# 默认主题
DEFAULT_THEME = "elegant_orange"


def get_theme(theme_name=None):
    """
    获取指定主题配置

    参数:
        theme_name: 主题名称，如果为None则返回默认主题

    返回:
        dict: 主题配置字典
    """
    if theme_name is None:
        theme_name = DEFAULT_THEME

    if theme_name not in PPT_THEMES:
        print(f"[警告] 未找到主题 '{theme_name}'，使用默认主题 '{DEFAULT_THEME}'")
        theme_name = DEFAULT_THEME

    return PPT_THEMES[theme_name]


def list_themes():
    """
    列出所有可用主题

    返回:
        list: 主题信息列表
    """
    return [
        {
            "id": theme_id,
            "name": theme_config["name"],
            "description": theme_config["description"],
            "preview_colors": theme_config["preview_colors"],
            "is_default": theme_id == DEFAULT_THEME
        }
        for theme_id, theme_config in PPT_THEMES.items()
    ]


def apply_theme_to_ppt_config(ppt_config, theme_name=None):
    """
    将主题应用到PPT配置（创建新配置字典，不修改原配置）

    参数:
        ppt_config: 原始PPT配置字典
        theme_name: 主题名称

    返回:
        dict: 新的PPT配置字典（应用了主题）
    """
    import copy

    theme = get_theme(theme_name)

    # 创建新配置字典（浅拷贝，因为只修改几个键）
    new_config = dict(ppt_config)

    # 更新字体配置
    new_config['fonts'] = theme['fonts']

    # 更新颜色配置
    new_config['colors'] = theme['colors']

    # 更新视觉美化配置（需要深拷贝column_layout以避免修改原配置）
    if 'column_layout' in ppt_config:
        new_config['column_layout'] = dict(ppt_config['column_layout'])
        new_config['column_layout']['visual_enhancements'] = theme['visual_enhancements']
        new_config['column_layout']['default_placeholder'] = theme['default_placeholder']

        # 保留其他column_layout配置（如left_column_width_ratio等）
        for key in ['enabled', 'always_use', 'left_column_width_ratio', 'right_column_width_ratio',
                    'column_gap', 'sidebar_vertical_center', 'sidebar_top_margin', 'image_sidebar']:
            if key in ppt_config['column_layout']:
                new_config['column_layout'][key] = ppt_config['column_layout'][key]

    print(f"[主题] 已应用主题: {theme['name']}")
    return new_config
