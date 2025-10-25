# -*- coding: utf-8 -*-
"""
PPT生成模块
核心功能：根据解析后的题目数据生成PPT文件
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Cm
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from config import PPT_CONFIG, RENDER_CONFIG
from themes import apply_theme_to_ppt_config
import subprocess, tempfile
import os
from math import ceil
from PIL import Image
import copy


class PPTGenerator:
    """
    PPT生成器类
    负责将题目数据转换为PPT演示文稿
    """
    
    def __init__(self, exam_data, theme=None):
        """
        初始化生成器

        参数:
            exam_data: 解析后的试卷数据字典
            theme: PPT主题名称（如 'elegant_orange', 'business_blue' 等）
        """
        self.exam_data = exam_data
        self.prs = None  # Presentation对象
        self.slide_count = 0  # 已生成的页数
        self.compression_mode = 'normal'  # 当前幻灯片的压缩模式

        print(f"🎨 PPTGenerator初始化 - 接收到的主题参数: {theme}")
        
        # 应用主题配置
        self.ppt_config = apply_theme_to_ppt_config(PPT_CONFIG, theme)
        
        print(f"   ✓ 主题配置已应用")
        
    def generate(self, output_path):
        """
        生成PPT文件
        
        参数:
            output_path: 输出文件路径
        返回:
            dict: 生成结果 {'success': True, 'slide_count': 41, 'file_size': 12345}
        """
        try:
            # 1. 创建空白PPT
            self.prs = Presentation()
            
            # 设置幻灯片尺寸（16:9）
            self.prs.slide_width = self.ppt_config['slide_width']
            self.prs.slide_height = self.ppt_config['slide_height']
            
            print(f"✓ 开始生成PPT...")
            
            # 2. 遍历所有大题和题目，为每个讲评单元生成一页
            for section in self.exam_data['sections']:
                for question in section['questions']:
                    self._generate_slide(section, question)
                    self.slide_count += 1
                    if self.slide_count % 10 == 0:
                        print(f"  已生成 {self.slide_count} 页...")
            
            # 3. 保存PPT文件
            self.prs.save(output_path)
            file_size = os.path.getsize(output_path)
            
            print(f"✓ PPT生成完成: {self.slide_count}页, {file_size/1024/1024:.2f}MB")
            
            return {
                'success': True,
                'slide_count': self.slide_count,
                'file_size': file_size,
                'output_path': output_path
            }
            
        except Exception as e:
            print(f"✗ PPT生成失败: {str(e)}")
            raise e
    
    def _estimate_slide_height(self, section, question):
        """
        估算幻灯片内容总高度

        参数:
            section: 大题数据
            question: 题目数据
        返回:
            float: 预估高度(Cm)
        """
        total = 0.5  # 顶部边距

        # 1. 标题区
        total += 1.2

        # 2. 大题背景
        if section['background_text'] or section.get('background_images'):
            if section['background_text']:
                height = self._estimate_text_height(section['background_text'], font_pt=14, min_cm=1, max_cm=6)
                total += 0.6 + height.cm
            images = section.get('background_images') or []
            if images:
                if len(images) == 1:
                    total += 4.5  # 单张图片估算
                else:
                    rows = ceil(len(images) / 2)
                    total += rows * 3.0  # 多张图片估算

        # 3. 题组共享背景
        scoped_text = question.get('scoped_background_text', '').strip()
        section_text = section['background_text'].strip() if section['background_text'] else ''
        show_scoped_text = scoped_text and scoped_text != section_text
        show_scoped_images = question.get('scoped_background_images') and len(question.get('scoped_background_images', [])) > 0
        if show_scoped_text or show_scoped_images:
            total += 0.6  # 标签
            if show_scoped_text:
                height = self._estimate_text_height(scoped_text, font_pt=14, min_cm=1, max_cm=5)
                total += height.cm
            if show_scoped_images:
                imgs = question.get('scoped_background_images') or []
                rows = ceil(len(imgs) / 2)
                total += rows * 2.5

        # 4. 主图
        scoped_imgs = set(question.get('scoped_background_images', []))
        section_imgs = set(section.get('background_images', []))
        bg_set = scoped_imgs | section_imgs
        question_imgs = question.get('images', [])
        main_img = question_imgs[0] if question_imgs else None
        if main_img and main_img not in bg_set:
            total += 5.0  # 主图估算

        # 5. 题干
        stem = question.get('content') or question.get('stem', '')
        if stem:
            height = self._estimate_text_height(stem, font_pt=20, min_cm=1, max_cm=5)
            total += 0.8 + height.cm

        # 6. 选项
        if question.get('options'):
            opts = question['options']
            for opt in opts:
                height = self._estimate_text_height(opt, font_pt=16, min_cm=0.6, max_cm=3)
                total += height.cm + 0.3

        return Cm(total)

    def _determine_compression_mode(self, estimated_height):
        """
        根据预估高度确定压缩模式

        参数:
            estimated_height: 预估的内容高度(Cm对象)
        返回:
            str: 压缩模式 ('normal'|'compressed'|'deep')
        """
        config = self.ppt_config['layout_compression']
        if not config['enabled']:
            return 'normal'

        thresholds = config['thresholds']
        height_cm = estimated_height.cm

        if height_cm < thresholds['normal'].cm:
            return 'normal'
        elif height_cm < thresholds['compressed'].cm:
            return 'compressed'
        else:
            return 'deep'

    def _get_scale(self, scale_type):
        """
        获取当前压缩模式下的缩放比例

        参数:
            scale_type: 'font_scale'|'image_scale'|'spacing_scale'
        返回:
            float: 缩放比例
        """
        config = self.ppt_config['layout_compression']
        mode_config = config['modes'][self.compression_mode]
        return mode_config.get(scale_type, 1.0)

    def _should_use_column_layout(self, section, question):
        """
        判断是否应该使用两列布局

        参数:
            section: 大题数据
            question: 题目数据
        返回:
            bool: True表示使用两列布局
        """
        config = PPT_CONFIG.get('column_layout', {})
        if not config.get('enabled', False):
            return False

        # 始终使用两列布局（统一样式）
        if config.get('always_use', False):
            return True

        # 如果没有设置always_use，检查是否有背景图片
        section_imgs = section.get('background_images', [])
        scoped_imgs = question.get('scoped_background_images', [])

        return len(section_imgs) > 0 or len(scoped_imgs) > 0

    def _collect_sidebar_images(self, section, question):
        """
        收集应该放入侧边栏的所有图片（背景图 + 题目主图）

        参数:
            section: 大题数据
            question: 题目数据
        返回:
            list: 图片路径列表
        """
        images = []

        print(f"\n[调试] 开始收集侧边栏图片 - 题目ID: {question.get('question_id', '?')}")

        # 收集大题背景图片
        section_imgs = section.get('background_images', [])
        print(f"  [调试] 大题背景图片: {len(section_imgs)}张")
        for i, img in enumerate(section_imgs):
            print(f"    [{i+1}] {img}")
        if section_imgs:
            images.extend(section_imgs)

        # 收集题组背景图片
        scoped_imgs = question.get('scoped_background_images', [])
        print(f"  [调试] 题组背景图片: {len(scoped_imgs)}张")
        for i, img in enumerate(scoped_imgs):
            print(f"    [{i+1}] {img}")
        if scoped_imgs:
            images.extend(scoped_imgs)

        # 收集题目主图（未在背景中出现的第一张图片）
        scoped_imgs_set = set(scoped_imgs)
        section_imgs_set = set(section_imgs)
        bg_set = scoped_imgs_set | section_imgs_set
        question_imgs = question.get('images', [])
        print(f"  [调试] 题目主图: {len(question_imgs)}张")
        for i, img in enumerate(question_imgs):
            print(f"    [{i+1}] {img}")
        main_img = question_imgs[0] if question_imgs else None
        if main_img and main_img not in bg_set:
            images.append(main_img)
            print(f"  [调试] 添加题目主图到侧边栏: {main_img}")

        # 去重（保持顺序）
        seen = set()
        unique_images = []
        for img in images:
            if img not in seen:
                seen.add(img)
                unique_images.append(img)

        print(f"  [调试] 最终收集到 {len(unique_images)} 张图片用于侧边栏")
        return unique_images

    def _add_visual_enhancements(self, slide):
        """
        添加视觉美化元素（背景、装饰线等）

        参数:
            slide: 幻灯片对象
        """
        config = self.ppt_config['column_layout']
        enhancements = config.get('visual_enhancements', {})

        if not enhancements.get('enabled', False):
            return

        print(f"\n[调试] 添加视觉美化元素")

        # 1. 整页背景色
        page_bg = enhancements.get('page_background', {})
        if page_bg.get('enabled', False):
            # 创建全屏背景矩形
            full_bg = slide.shapes.add_shape(
                1,  # 矩形
                Cm(0), Cm(0),
                self.ppt_config['slide_width'], self.ppt_config['slide_height']
            )
            full_bg.fill.solid()
            full_bg.fill.fore_color.rgb = RGBColor(*page_bg.get('color', (253, 250, 246)))
            full_bg.line.fill.background()
            print(f"  ✅ 整页背景已添加（米白色）")

        # 2. 左侧列背景（白色卡片）
        sidebar_bg = enhancements.get('sidebar_background', {})
        if sidebar_bg.get('enabled', False):
            sidebar_width = self.ppt_config['slide_width'] * config['left_column_width_ratio']
            slide_height = self.ppt_config['slide_height']

            # 创建左侧背景矩形（白色卡片效果）
            left_bg = slide.shapes.add_shape(
                1,  # 矩形
                Cm(0.3), Cm(0.3),  # 留一点边距
                sidebar_width + Cm(0.2), slide_height - Cm(0.6)  # 留边距
            )

            # 设置填充颜色
            left_bg.fill.solid()
            left_bg.fill.fore_color.rgb = RGBColor(*sidebar_bg.get('color', (255, 255, 255)))
            left_bg.fill.transparency = 1 - sidebar_bg.get('opacity', 0.95)

            # 添加边框（淡色）
            left_bg.line.color.rgb = RGBColor(240, 240, 240)
            left_bg.line.width = Pt(0.5)

            print(f"  ✅ 左侧白色卡片已添加")

        # 3. 右侧内容装饰线（橙色竖线）
        accent_line = enhancements.get('accent_line', {})
        if accent_line.get('enabled', False) and accent_line.get('position') == 'left':
            # 在右侧内容区域左边添加一条竖线
            sidebar_width = self.ppt_config['slide_width'] * config['left_column_width_ratio']
            column_gap = config['column_gap']
            line_x = sidebar_width + column_gap + Cm(0.15)

            line = slide.shapes.add_shape(
                1,  # 矩形（用细矩形作为线）
                line_x, Cm(1.2),  # 从标题下方开始
                accent_line.get('width', Pt(3)), self.ppt_config['slide_height'] - Cm(2.2)  # 竖线
            )

            # 设置线条颜色
            line.fill.solid()
            line.fill.fore_color.rgb = RGBColor(*accent_line.get('color', (230, 126, 34)))

            # 移除边框
            line.line.fill.background()

            print(f"  ✅ 橙色装饰线已添加")

    def _add_default_placeholder(self, slide, start_top):
        """
        添加默认装饰占位图（当没有实际图片时）

        参数:
            slide: 幻灯片对象
            start_top: 起始垂直位置
        返回:
            float: 占位图底部位置
        """
        config = self.ppt_config['column_layout']
        placeholder_config = config.get('default_placeholder', {})

        if not placeholder_config.get('enabled', False):
            return start_top

        print(f"\n[调试] 添加默认占位图")

        # 侧边栏参数
        sidebar_width = self.ppt_config['slide_width'] * config['left_column_width_ratio']
        left = Cm(0.5)

        # 获取占位图高度（使用配置或默认值）
        placeholder_height = placeholder_config.get('height', Cm(7.0))
        print(f"  占位图高度: {placeholder_height}")

        # 添加顶部留白（不顶着标题）
        top_margin = config.get('sidebar_top_margin', Cm(2.0))
        actual_top = start_top + top_margin
        print(f"  顶部留白: {top_margin}, 实际位置: {actual_top}")

        # 添加一个矩形形状作为占位图
        shape = slide.shapes.add_shape(
            1,  # 矩形
            left, actual_top,
            sidebar_width, placeholder_height
        )

        # 设置渐变填充
        fill = shape.fill
        fill.gradient()
        fill.gradient_angle = 90.0  # 垂直渐变

        # 设置渐变色
        gradient_stops = fill.gradient_stops
        gradient_stops[0].color.rgb = RGBColor(*placeholder_config.get('color_start', (70, 130, 180)))
        gradient_stops[1].color.rgb = RGBColor(*placeholder_config.get('color_end', (135, 206, 250)))

        # 设置透明度
        shape.fill.transparency = placeholder_config.get('opacity', 0.15)

        # 移除边框
        shape.line.fill.background()

        print(f"  ✅ 占位图添加完成")
        return actual_top + placeholder_height

    def _add_sidebar_images(self, slide, images, start_top):
        """
        在左侧边栏添加背景图片

        参数:
            slide: 幻灯片对象
            images: 图片路径列表
            start_top: 起始垂直位置
        返回:
            float: 侧边栏底部位置
        """
        config = self.ppt_config['column_layout']
        image_config = config['image_sidebar']

        print(f"\n[调试] _add_sidebar_images 被调用")
        print(f"  [调试] 接收到 {len(images) if images else 0} 张图片")

        # 如果没有图片，显示默认占位图
        if not images or len(images) == 0:
            print(f"  [调试] 没有图片，使用默认占位图")
            return self._add_default_placeholder(slide, start_top)

        # 侧边栏参数
        sidebar_width = self.ppt_config['slide_width'] * config['left_column_width_ratio']
        left = Cm(0.5)

        # 图片参数
        image_scale = self._get_scale('image_scale')
        spacing_scale = self._get_scale('spacing_scale')
        img_gap = image_config['image_gap'] * spacing_scale
        max_images = image_config['max_images']
        keep_aspect_ratio = image_config.get('keep_aspect_ratio', True)

        # 只显示前N张图片
        display_images = images[:max_images]
        print(f"  [调试] 将显示前 {len(display_images)} 张图片（最多{max_images}张）")
        print(f"  [调试] 保持宽高比: {keep_aspect_ratio}")

        # ========== 第一步：预计算所有图片高度以实现垂直居中 ==========
        image_heights = []
        sidebar_width_px = int(sidebar_width)

        for img_path in display_images:
            if not os.path.exists(img_path):
                continue
            try:
                # 使用PIL获取原始图片尺寸
                with Image.open(img_path) as img:
                    orig_width, orig_height = img.size
                    # 根据侧边栏宽度计算缩放后的高度
                    aspect_ratio = orig_height / orig_width
                    scaled_height = int(sidebar_width_px * aspect_ratio)
                    image_heights.append(scaled_height)
                    print(f"    预计算图片: {os.path.basename(img_path)}, 原始{orig_width}x{orig_height}, 缩放后高度约{scaled_height}")
            except Exception as e:
                print(f"    预计算图片失败: {e}")
                continue

        if not image_heights:
            print(f"  [调试] 没有有效图片，使用默认占位图")
            return self._add_default_placeholder(slide, start_top)

        # 计算总高度
        total_images_height = sum(image_heights)
        total_gaps_height = int(img_gap) * (len(image_heights) - 1) if len(image_heights) > 1 else 0
        total_content_height = total_images_height + total_gaps_height

        # 计算可用高度（幻灯片高度 - 标题区）
        available_height = int(self.ppt_config['slide_height']) - int(start_top)

        # 计算垂直居中的起始位置
        vertical_margin = (available_height - total_content_height) // 2
        vertical_margin = max(vertical_margin, int(Cm(1.0)))  # 至少1cm上边距

        current_top = start_top + vertical_margin
        print(f"  [调试] 垂直居中计算: 可用高度={available_height}, 内容总高={total_content_height}, 上边距={vertical_margin}")
        print(f"  [调试] 起始位置: {current_top}")

        # ========== 第二步：实际添加图片 ==========
        added_count = 0
        for i, img_path in enumerate(display_images):
            print(f"\n  [调试] 处理图片 {i+1}/{len(display_images)}: {img_path}")

            # 检查文件是否存在
            exists = os.path.exists(img_path)
            print(f"    文件存在: {exists}")

            if not exists:
                print(f"    ⚠️ 跳过不存在的文件")
                continue

            try:
                print(f"    正在添加图片到幻灯片...")

                # 保持宽高比，只设置宽度
                pic = slide.shapes.add_picture(img_path, left, current_top, width=sidebar_width)
                actual_height = pic.height
                print(f"    保持宽高比: 宽度={sidebar_width}, 实际高度={actual_height}")

                current_top += actual_height + img_gap
                added_count += 1
                print(f"    ✅ 图片添加成功 ({added_count})")
            except Exception as e:
                print(f"    ❌ 图片加载失败: {e}")
                import traceback
                traceback.print_exc()
                continue

        print(f"\n  [调试] 侧边栏共添加 {added_count} 张图片（垂直居中）")
        return current_top

    def _generate_slide(self, section, question):
        """
        为单个讲评单元生成一页PPT（与前端预览完全一致）

        参数:
            section: 所属大题数据
            question: 题目数据
        """
        # 估算内容高度并确定压缩模式
        estimated_height = self._estimate_slide_height(section, question)
        self.compression_mode = self._determine_compression_mode(estimated_height)

        # 检查是否使用两列布局
        use_column_layout = self._should_use_column_layout(section, question)

        if self.compression_mode != 'normal':
            print(f"  [压缩] 题{question.get('question_id')}: 预估{estimated_height.cm:.1f}cm, 使用{self.compression_mode}模式")
        if use_column_layout:
            print(f"  [布局] 题{question.get('question_id')}: 使用两列布局（图片侧边栏）")

        # 添加空白幻灯片
        blank_layout = self.prs.slide_layouts[6]  # 空白布局
        slide = self.prs.slides.add_slide(blank_layout)

        # 当前垂直位置（从上到下累加）
        spacing_scale = self._get_scale('spacing_scale')
        current_top = Cm(0.5 * spacing_scale)

        # 如果使用两列布局，添加视觉美化元素
        if use_column_layout:
            self._add_visual_enhancements(slide)

        # 如果使用两列布局，先在左侧添加图片侧边栏（包含所有图片）
        if use_column_layout:
            sidebar_images = self._collect_sidebar_images(section, question)
            self._add_sidebar_images(slide, sidebar_images, current_top)

        # 1. 添加标题区
        current_top = self._add_title(slide, section, question, current_top, use_column_layout)

        # 2. 添加大题级别的背景材料
        if use_column_layout:
            # 两列模式：只显示背景文字（图片已在侧边栏）
            if section['background_text']:
                current_top = self._add_background_text_only(slide, section, current_top, use_column_layout)
        else:
            # 普通模式：正常显示文字和图片
            if section['background_text'] or section.get('background_images'):
                current_top = self._add_background(slide, section, current_top)

        # 3. 添加局部共享背景（题组背景，如果有且不同于大题背景）
        scoped_text = question.get('scoped_background_text', '').strip()
        section_text = section['background_text'].strip() if section['background_text'] else ''
        show_scoped_text = scoped_text and scoped_text != section_text

        if use_column_layout:
            # 两列模式：只显示题组背景文字（图片已在侧边栏）
            if show_scoped_text:
                current_top = self._add_scoped_background_text_only(slide, question, current_top, use_column_layout)
        else:
            # 普通模式：正常显示
            show_scoped_images = question.get('scoped_background_images') and len(question.get('scoped_background_images', [])) > 0
            if show_scoped_text or show_scoped_images:
                current_top = self._add_scoped_background(slide, question, current_top, show_scoped_text, show_scoped_images)

        # 4. 添加题目主图（仅在普通模式下显示，两列模式下已在侧边栏）
        if not use_column_layout:
            scoped_imgs = set(question.get('scoped_background_images', []))
            section_imgs = set(section.get('background_images', []))
            bg_set = scoped_imgs | section_imgs
            question_imgs = question.get('images', [])
            main_img = question_imgs[0] if question_imgs else None
            if main_img and main_img not in bg_set:
                current_top = self._add_question_images(slide, [main_img], current_top, use_column_layout)

        # 5. 添加本题题干区
        current_top = self._add_question_stem(slide, question, current_top, use_column_layout)

        # 6. 添加选项区（如果有）
        if question['options']:
            current_top = self._add_options(slide, question, current_top, use_column_layout)
    
    def _add_title(self, slide, section, question, top, use_column_layout=False):
        """
        添加标题区
        格式：大题名称 > 题号

        参数:
            slide: 幻灯片对象
            section: 大题数据
            question: 题目数据
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 下一个元素的垂直位置
        """
        # 构建标题文本
        section_name = f"{section['section_number']}、{section['section_title']}" if section['section_title'] else section['section_number']
        title_text = f"{section_name} > 题{question['question_id']}"

        # 创建文本框（两列模式下跨越整个宽度）
        left = Cm(0.5)
        width = Cm(24.5)
        height = Cm(1.2)

        textbox = slide.shapes.add_textbox(left, top, width, height)
        text_frame = textbox.text_frame
        text_frame.word_wrap = True

        # 设置文本
        p = text_frame.paragraphs[0]
        p.text = title_text
        p.alignment = PP_ALIGN.LEFT

        # 设置字体（应用缩放）
        font = p.font
        font_scale = self._get_scale('font_scale')
        font.name = self.ppt_config['fonts']['title']['name']
        font.size = Pt(self.ppt_config['fonts']['title']['size'] * font_scale)
        font.bold = self.ppt_config['fonts']['title']['bold']
        font.color.rgb = RGBColor(*self.ppt_config['fonts']['title']['color'])

        # 设置标题栏渐变背景（优雅橙）
        fill = textbox.fill
        fill.gradient()
        fill.gradient_angle = 0  # 水平渐变

        # 设置渐变色
        gradient_stops = fill.gradient_stops
        gradient_stops[0].color.rgb = RGBColor(*self.ppt_config['colors']['title_bg'])  # 橙色
        gradient_stops[1].color.rgb = RGBColor(*self.ppt_config['colors'].get('title_bg_gradient', (241, 148, 138)))  # 淡橙色

        print(f"  [调试] 标题栏渐变背景: {self.ppt_config['colors']['title_bg']} -> {self.ppt_config['colors'].get('title_bg_gradient', (241, 148, 138))}")

        spacing_scale = self._get_scale('spacing_scale')
        return top + height + Cm(0.3 * spacing_scale)
    
    def _add_background(self, slide, section, top):
        """
        添加背景材料区
        
        参数:
            slide: 幻灯片对象
            section: 大题数据
            top: 当前垂直位置
        返回:
            float: 下一个元素的垂直位置
        """
        left = Cm(0.5)
        width = Cm(24.5)
        
        # 添加标签"【共享背景】"
        label_height = Cm(0.6)
        label_box = slide.shapes.add_textbox(left, top, width, label_height)
        label_frame = label_box.text_frame
        label_p = label_frame.paragraphs[0]
        label_p.text = "【共享背景】"
        label_p.alignment = PP_ALIGN.LEFT
        label_font = label_p.font
        label_font.name = self.ppt_config['fonts']['background']['name']
        label_font.size = Pt(14)
        label_font.color.rgb = RGBColor(*self.ppt_config['colors']['background_label'])
        
        top += label_height
        
        # 添加背景文本（如果有）
        text_height = Cm(0)
        if section['background_text']:
            font_scale = self._get_scale('font_scale')
            text_height = self._estimate_text_height(section['background_text'], font_pt=16, min_cm=2, max_cm=12)

            textbox = slide.shapes.add_textbox(left, top, width, text_height)
            text_frame = textbox.text_frame
            text_frame.word_wrap = True
            text_frame.text = section['background_text']

            # 设置字体（应用缩放）
            for paragraph in text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT
                paragraph.line_spacing = 1.5
                for run in paragraph.runs:
                    run.font.name = self.ppt_config['fonts']['background']['name']
                    run.font.size = Pt(self.ppt_config['fonts']['background']['size'] * font_scale)
                    run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['background']['color'])
            top += text_height
        
        # 添加背景图片（如有）
        # 如果只有1张图片，单列居中显示，允许更大尺寸
        # 如果有多张图片，按两列缩略排布
        images = section.get('background_images') or []
        print(f"  [DEBUG] 大题'{section.get('section_title', '?')}'背景图片: {len(images)}张")
        if images:
            image_scale = self._get_scale('image_scale')
            spacing_scale = self._get_scale('spacing_scale')
            gap = Cm(0.3 * spacing_scale)

            if len(images) == 1:
                # 单张图片：居中显示，应用缩放
                max_width_single = Cm(16 * image_scale)
                max_height_single = Cm(8 * image_scale)
                img_path = images[0]
                try:
                    if os.path.exists(img_path):
                        # 先按宽度添加
                        pic = slide.shapes.add_picture(img_path, left + Cm(4), top, width=max_width_single)
                        # 如果高度超过限制，按比例缩小
                        if pic.height > max_height_single:
                            ratio = float(max_height_single) / float(pic.height)
                            pic.height = int(max_height_single)
                            pic.width = int(float(pic.width) * ratio)
                        top += pic.height + gap
                except Exception as e:
                    print(f" ⚠️  插入背景图片失败: {os.path.basename(img_path)} - {e}")
            else:
                # 多张图片：两列布局，应用缩放
                col_width = (width - gap) / 2
                max_img_height = Cm(5 * image_scale)
                rows = ceil(len(images) / 2)

                for idx, img_path in enumerate(images):
                    col = idx % 2
                    row = idx // 2
                    x = left + col * (col_width + gap)
                    y = top + row * (max_img_height + gap)
                    try:
                        if not os.path.exists(img_path):
                            continue
                        pic = slide.shapes.add_picture(img_path, x, y, width=col_width)
                        # 限高
                        if pic.height > max_img_height:
                            scale = float(max_img_height) / float(pic.height)
                            pic.height = int(max_img_height)
                            pic.width = int(float(pic.width) * scale)
                    except Exception as e:
                        print(f" ⚠️  插入背景图片失败: {os.path.basename(img_path)} - {e}")

                grid_height = rows * (max_img_height + gap)
                top += grid_height
        
        # 添加分隔线
        line_top = top + Cm(0.2)
        line = slide.shapes.add_connector(1, left, line_top, left + width, line_top)
        line.line.color.rgb = RGBColor(*self.ppt_config['colors']['divider'])
        line.line.width = Pt(1)

        return line_top + Cm(0.3)

    def _add_background_text_only(self, slide, section, top, use_column_layout=False):
        """
        添加背景材料区（仅文字，两列布局模式使用）

        参数:
            slide: 幻灯片对象
            section: 大题数据
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 下一个元素的垂直位置
        """
        # 计算右列的left和width
        if use_column_layout:
            config = self.ppt_config['column_layout']
            slide_width = self.ppt_config['slide_width']
            left = slide_width * config['left_column_width_ratio'] + config['column_gap'] + Cm(0.5)
            width = slide_width * config['right_column_width_ratio'] - Cm(0.5)
        else:
            left = Cm(0.5)
            width = Cm(24.5)

        # 添加标签"【共享背景】"
        label_height = Cm(0.6)
        label_box = slide.shapes.add_textbox(left, top, width, label_height)
        label_frame = label_box.text_frame
        label_p = label_frame.paragraphs[0]
        label_p.text = "【共享背景】"
        label_p.alignment = PP_ALIGN.LEFT
        label_font = label_p.font
        label_font.name = self.ppt_config['fonts']['background']['name']
        label_font.size = Pt(14)
        label_font.color.rgb = RGBColor(*self.ppt_config['colors']['background_label'])

        top += label_height

        # 添加背景文本（如果有）
        text_height = Cm(0)
        if section['background_text']:
            font_scale = self._get_scale('font_scale')
            text_height = self._estimate_text_height(section['background_text'], font_pt=16, min_cm=2, max_cm=12)

            textbox = slide.shapes.add_textbox(left, top, width, text_height)
            text_frame = textbox.text_frame
            text_frame.word_wrap = True
            text_frame.text = section['background_text']

            # 设置字体（应用缩放）
            for paragraph in text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT
                paragraph.line_spacing = 1.5
                for run in paragraph.runs:
                    run.font.name = self.ppt_config['fonts']['background']['name']
                    run.font.size = Pt(self.ppt_config['fonts']['background']['size'] * font_scale)
                    run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['background']['color'])
            top += text_height

        # 添加分隔线
        spacing_scale = self._get_scale('spacing_scale')
        line_top = top + Cm(0.2 * spacing_scale)
        line = slide.shapes.add_connector(1, left, line_top, left + width, line_top)
        line.line.color.rgb = RGBColor(*self.ppt_config['colors']['divider'])
        line.line.width = Pt(1)

        return line_top + Cm(0.3 * spacing_scale)

    def _add_scoped_background_text_only(self, slide, question, top, use_column_layout=False):
        """
        添加题组共享背景区（仅文字，两列布局模式使用）

        参数:
            slide: 幻灯片对象
            question: 题目数据
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 下一个元素的垂直位置
        """
        # 计算右列的left和width
        if use_column_layout:
            config = self.ppt_config['column_layout']
            slide_width = self.ppt_config['slide_width']
            left = slide_width * config['left_column_width_ratio'] + config['column_gap'] + Cm(0.5)
            width = slide_width * config['right_column_width_ratio'] - Cm(0.5)
        else:
            left = Cm(0.5)
            width = Cm(24.5)

        # 添加标签"【题组背景】"
        label_height = Cm(0.6)
        label_box = slide.shapes.add_textbox(left, top, width, label_height)
        label_frame = label_box.text_frame
        label_p = label_frame.paragraphs[0]
        label_p.text = "【题组背景】"
        label_p.alignment = PP_ALIGN.LEFT
        label_font = label_p.font
        label_font.name = self.ppt_config['fonts']['background']['name']
        label_font.size = Pt(14)
        label_font.color.rgb = RGBColor(*self.ppt_config['colors']['background_label'])

        top += label_height

        # 添加题组背景文本
        scoped_text = question.get('scoped_background_text', '').strip()
        if scoped_text:
            font_scale = self._get_scale('font_scale')
            text_height = self._estimate_text_height(scoped_text, font_pt=14, min_cm=1, max_cm=8)

            textbox = slide.shapes.add_textbox(left, top, width, text_height)
            text_frame = textbox.text_frame
            text_frame.word_wrap = True
            text_frame.text = scoped_text

            # 设置字体（应用缩放）
            for paragraph in text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT
                paragraph.line_spacing = 1.5
                for run in paragraph.runs:
                    run.font.name = self.ppt_config['fonts']['background']['name']
                    run.font.size = Pt(self.ppt_config['fonts']['background']['size'] * font_scale)
                    run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['background']['color'])
            top += text_height

        # 添加分隔线
        spacing_scale = self._get_scale('spacing_scale')
        line_top = top + Cm(0.2 * spacing_scale)
        line = slide.shapes.add_connector(1, left, line_top, left + width, line_top)
        line.line.color.rgb = RGBColor(*self.ppt_config['colors']['divider'])
        line.line.width = Pt(1)

        return line_top + Cm(0.3 * spacing_scale)

    def _add_parent_stem(self, slide, question, top):
        """
        添加上级题干区
        
        参数:
            slide: 幻灯片对象
            question: 题目数据
            top: 当前垂直位置
        返回:
            float: 下一个元素的垂直位置
        """
        left = Cm(0.5)
        width = Cm(24.5)
        
        # 添加标签"【题干】"
        label_height = Cm(0.6)
        label_box = slide.shapes.add_textbox(left, top, width, label_height)
        label_frame = label_box.text_frame
        label_p = label_frame.paragraphs[0]
        label_p.text = "【题干】"
        label_p.alignment = PP_ALIGN.LEFT
        label_font = label_p.font
        label_font.name = self.ppt_config['fonts']['background']['name']
        label_font.size = Pt(14)
        label_font.color.rgb = RGBColor(128, 128, 128)
        
        top += label_height
        
        # 添加上级题干文本
        text_height = self._estimate_text_height(question['parent_stem'], font_pt=18, min_cm=1.5, max_cm=8)
        
        textbox = slide.shapes.add_textbox(left, top, width, text_height)
        text_frame = textbox.text_frame
        text_frame.word_wrap = True
        text_frame.text = question['parent_stem']
        
        # 设置字体
        for paragraph in text_frame.paragraphs:
            paragraph.alignment = PP_ALIGN.LEFT
            paragraph.line_spacing = 1.5
            for run in paragraph.runs:
                run.font.name = self.ppt_config['fonts']['parent_stem']['name']
                run.font.size = Pt(self.ppt_config['fonts']['parent_stem']['size'])
                run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['parent_stem']['color'])
        
        top += text_height
        
        # 添加上级题干图片（仅在第一次显示该parent_stem时添加，避免重复）
        parent_stem_text = question.get('parent_stem', '')
        parent_images = question.get('parent_stem_images') or []
        if parent_images and parent_stem_text not in self.parent_stem_shown:
            top = self._add_question_images(slide, parent_images, top)
            self.parent_stem_shown.add(parent_stem_text)
        
        # 添加分隔线
        line_top = top + Cm(0.2)
        line = slide.shapes.add_connector(1, left, line_top, left + width, line_top)
        line.line.color.rgb = RGBColor(*self.ppt_config['colors']['divider'])
        line.line.width = Pt(1)
        
        return line_top + Cm(0.3)
    
    def _add_question_stem(self, slide, question, top, use_column_layout=False):
        """
        添加本题题干区

        参数:
            slide: 幻灯片对象
            question: 题目数据
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 下一个元素的垂直位置
        """
        # 计算位置和宽度
        if use_column_layout:
            config = self.ppt_config['column_layout']
            slide_width = self.ppt_config['slide_width']
            left = slide_width * config['left_column_width_ratio'] + config['column_gap'] + Cm(0.5)
            width = slide_width * config['right_column_width_ratio'] - Cm(0.5)
        else:
            left = Cm(0.5)
            width = Cm(24.5)
        
        # 构建完整题干文本（包含分值和题型）
        stem_text = ""
        if question['score'] or question['question_type']:
            metadata = []
            if question['score']:
                metadata.append(f"（{question['score']}）")
            if question['question_type']:
                metadata.append(f"（{question['question_type']}）")
            stem_text = "".join(metadata) + question['stem']
        else:
            stem_text = question['stem']
        
        # 计算文本高度（更稳健的估算）
        text_height = self._estimate_text_height(stem_text, font_pt=20, min_cm=2, max_cm=10)
        
        textbox = slide.shapes.add_textbox(left, top, width, text_height)
        text_frame = textbox.text_frame
        text_frame.word_wrap = True
        
        # 创建段落
        p = text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.5
        
        # 分段添加文本（分值/题型用红色，题干用黑色）
        if question['score'] or question['question_type']:
            # 添加元数据（红色）
            metadata_text = ""
            if question['score']:
                metadata_text += f"（{question['score']}）"
            if question['question_type']:
                metadata_text += f"（{question['question_type']}）"
            
            font_scale = self._get_scale('font_scale')
            run = p.add_run()
            run.text = metadata_text
            run.font.name = self.ppt_config['fonts']['metadata']['name']
            run.font.size = Pt(self.ppt_config['fonts']['metadata']['size'] * font_scale)
            run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['metadata']['color'])

            # 添加题干（黑色）
            run = p.add_run()
            run.text = question['stem']
            run.font.name = self.ppt_config['fonts']['question']['name']
            run.font.size = Pt(self.ppt_config['fonts']['question']['size'] * font_scale)
            run.font.color.rgb = RGBColor(*self.ppt_config['fonts']['question']['color'])
        else:
            # 只有题干
            font_scale = self._get_scale('font_scale')
            p.text = question['stem']
            p.font.name = self.ppt_config['fonts']['question']['name']
            p.font.size = Pt(self.ppt_config['fonts']['question']['size'] * font_scale)
            p.font.bold = self.ppt_config['fonts']['question']['bold']
            p.font.color.rgb = RGBColor(*self.ppt_config['fonts']['question']['color'])

        spacing_scale = self._get_scale('spacing_scale')
        return top + text_height + Cm(0.3 * spacing_scale)
    
    def _add_options(self, slide, question, top, use_column_layout=False):
        """
        添加选项区

        参数:
            slide: 幻灯片对象
            question: 题目数据
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 下一个元素的垂直位置
        """
        # 计算位置和宽度
        if use_column_layout:
            config = self.ppt_config['column_layout']
            slide_width = self.ppt_config['slide_width']
            left = slide_width * config['left_column_width_ratio'] + config['column_gap'] + Cm(1.5)
            width = slide_width * config['right_column_width_ratio'] - Cm(1.5)
        else:
            left = Cm(1.5)  # 选项左缩进
            width = Cm(23.5)
        
        # 计算所有选项的总高度
        option_count = len(question['options'])
        total_height = Cm(option_count * 0.8)  # 每个选项约0.8cm高
        
        textbox = slide.shapes.add_textbox(left, top, width, total_height)
        text_frame = textbox.text_frame
        text_frame.word_wrap = True
        
        # 添加每个选项
        for i, option in enumerate(question['options']):
            if i > 0:
                p = text_frame.add_paragraph()
            else:
                p = text_frame.paragraphs[0]
            
            p.text = option
            p.alignment = PP_ALIGN.LEFT
            p.space_after = Pt(8)
            
            # 设置字体（应用缩放）
            font_scale = self._get_scale('font_scale')
            font = p.font
            font.name = self.ppt_config['fonts']['option']['name']
            font.size = Pt(self.ppt_config['fonts']['option']['size'] * font_scale)
            font.color.rgb = RGBColor(*self.ppt_config['fonts']['option']['color'])

        spacing_scale = self._get_scale('spacing_scale')
        return top + total_height + Cm(0.3 * spacing_scale)

    def _add_question_images(self, slide, images, top, use_column_layout=False):
        """
        在题干/选项之后追加题目相关图片（单列），按顺序纵向排列。
        智能调整图片大小以确保所有图片都在页面内显示（方案A：MVP）。

        参数:
            slide: 幻灯片对象
            images: 图片路径列表
            top: 当前垂直位置
            use_column_layout: 是否使用两列布局
        返回:
            float: 更新后的垂直位置
        """
        if not images:
            return top

        # 计算位置和宽度
        image_scale = self._get_scale('image_scale')
        spacing_scale = self._get_scale('spacing_scale')

        if use_column_layout:
            config = self.ppt_config['column_layout']
            slide_width = self.ppt_config['slide_width']
            left_col_width = slide_width * config['left_column_width_ratio']
            right_col_left = left_col_width + config['column_gap'] + Cm(0.5)
            right_col_width = slide_width * config['right_column_width_ratio'] - Cm(0.5)

            left = right_col_left + (right_col_width - Cm(10 * image_scale)) / 2  # 居中
            max_width = Cm(10 * image_scale)
        else:
            left = Cm(4)
            max_width = Cm(18 * image_scale)

        gap = Cm(0.3 * spacing_scale)
        
        # 计算剩余可用高度（严格限制在页面内）
        slide_height = self.ppt_config['slide_height']  # 通常是Cm(19.05)
        available_height = slide_height - top - Cm(0.5)  # 留0.5cm底部边距
        
        # 如果可用高度不足，使用最小高度（强制添加图片）
        if available_height <= Cm(1):
            available_cm = float(available_height) / 360000 if available_height > 0 else 0
            print(f" ⚠️  页面空间严重不足(剩余{available_cm:.1f}cm)，图片将使用最小尺寸")
            available_height = Cm(2) * len(images)  # 每张至少2cm
        
        img_count = len(images)
        
        # 计算每张图片的最大高度（必须在页面内）
        # 公式：(可用高度 - 间隙总和) / 图片数量
        max_height_per_img = (available_height - gap * (img_count - 1)) / img_count
        
        # 设置合理的最小高度：2cm（确保能看清）
        # 如果计算出的高度小于2cm，使用2cm但可能超出页面
        min_reasonable_height = Cm(2)
        if max_height_per_img < min_reasonable_height:
            # 空间严重不足，使用最小高度
            max_height_per_img = min_reasonable_height
            print(f" ⚠️  页面空间不足，{img_count}张图片将缩小至{min_reasonable_height.cm:.1f}cm")
        
        cur_top = top
        for idx, img_path in enumerate(images, 1):
            try:
                if not os.path.exists(img_path):
                    continue
                    
                # 添加图片，限制最大宽度
                pic = slide.shapes.add_picture(img_path, left, cur_top, width=max_width)
                
                # 强制调整图片高度以适应页面
                if pic.height > max_height_per_img:
                    ratio = float(max_height_per_img) / float(pic.height)
                    new_height = int(max_height_per_img)
                    new_width = int(float(pic.width) * ratio)
                    
                    # 确保尺寸有效（大于0）
                    if new_height > 0 and new_width > 0:
                        pic.height = new_height
                        pic.width = new_width
                
                cur_top = cur_top + pic.height + gap
            except Exception as e:
                print(f" ⚠️  插入题目图片失败: {os.path.basename(img_path)} - {e}")
                pass
        
        return cur_top

    def _add_scoped_background(self, slide, question, top, show_text=True, show_images=True):
        """添加题目前的局部共享背景（题组背景）"""
        left = Cm(0.5)
        width = Cm(24.5)
        label_height = Cm(0.6)
        label_box = slide.shapes.add_textbox(left, top, width, label_height)
        label_frame = label_box.text_frame
        label_p = label_frame.paragraphs[0]
        label_p.text = "背景："  # 与前端一致
        label_p.alignment = PP_ALIGN.LEFT
        label_font = label_p.font
        label_font.name = self.ppt_config['fonts']['background']['name']
        label_font.size = Pt(14)
        label_font.color.rgb = RGBColor(*self.ppt_config['colors']['background_label'])
        top += label_height

        # 文本（仅在show_text=True时显示）
        text_height = Cm(0)
        if show_text:
            text = question.get('scoped_background_text') or ''
            if text:
                font_scale = self._get_scale('font_scale')
                text_height = self._estimate_text_height(text, font_pt=16, min_cm=1.5, max_cm=10)
                box = slide.shapes.add_textbox(left, top, width, text_height)
                tf = box.text_frame
                tf.word_wrap = True
                tf.text = text
                for p in tf.paragraphs:
                    p.alignment = PP_ALIGN.LEFT
                    p.line_spacing = 1.5
                    for run in p.runs:
                        run.font.name = self.ppt_config['fonts']['background']['name']
                        run.font.size = Pt(14 * font_scale)
                        run.font.color.rgb = RGBColor(100, 100, 100)
                top += text_height

        # 图片（仅在show_images=True时显示）
        if show_images:
            imgs = question.get('scoped_background_images') or []
            if imgs:
                image_scale = self._get_scale('image_scale')
                spacing_scale = self._get_scale('spacing_scale')
                gap = Cm(0.3 * spacing_scale)
                maxw = (width - gap) / 2
                maxh = Cm(3.5 * image_scale)
                from math import ceil
                rows = ceil(len(imgs) / 2)
                for idx, pth in enumerate(imgs):
                    col = idx % 2
                    row = idx // 2
                    x = left + col * (maxw + gap)
                    y = top + row * (maxh + gap)
                    try:
                        if os.path.exists(pth):
                            pic = slide.shapes.add_picture(pth, x, y, width=maxw)
                            if pic.height > maxh:
                                scale = maxh / float(pic.height)
                                pic.height = maxh
                                pic.width = int(pic.width * scale)
                    except Exception as e:
                        print(f" ⚠️  插入题组背景图片失败: {os.path.basename(pth)} - {e}")
                top = top + rows * (maxh + gap)

        # 分隔线
        line_top = top + Cm(0.2)
        line = slide.shapes.add_connector(1, left, line_top, left + width, line_top)
        line.line.color.rgb = RGBColor(*self.ppt_config['colors']['divider'])
        line.line.width = Pt(1)
        return line_top + Cm(0.3)

    def _add_placeholder(self, slide, top):
        """插入图表占位文本框。"""
        left = Cm(4)
        width = Cm(18)
        height = Cm(1.0)
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = RENDER_CONFIG.get('placeholder_text', '[图表占位]')
        p.alignment = PP_ALIGN.LEFT
        font = p.font
        font.name = self.ppt_config['fonts']['background']['name']
        font.size = Pt(16)
        font.color.rgb = RGBColor(120, 120, 120)

    # ------------------------------
    # 渲染兜底：将整页渲染为PNG，再插入图片
    # ------------------------------
    def _try_render_and_insert(self, slide, top):
        try:
            if RENDER_CONFIG.get('mode','off') == 'off':
                return False
            source = self.exam_data.get('source_path')
            if not source or not os.path.exists(source):
                return False
            # 使用libreoffice将文档导出为PNG（每页一张）
            outdir = tempfile.mkdtemp(prefix='docxpng_')
            cmd = ['soffice', '--headless', '--convert-to', 'png', '--outdir', outdir, source]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            # 选择第一页PNG作为兜底（简化：对于本题，插入渲染图提供视觉参考）
            pngs = sorted([os.path.join(outdir, f) for f in os.listdir(outdir) if f.lower().endswith('.png')])
            if not pngs:
                return False
            left = Cm(1)
            width = Cm(23)
            slide.shapes.add_picture(pngs[0], left, top, width=width)
            return True
        except Exception:
            return False

    # ------------------------------
    # 文本高度估算（避免图片与文本重叠）
    # ------------------------------
    def _estimate_text_height(self, text: str, font_pt: int, min_cm: float, max_cm: float):
        """
        根据文本长度与换行估算高度：
        - 估算每行可容纳字符数（与字号近似相关，16pt≈32字/行，20pt≈26字/行）
        - 统计显式换行数
        - 行高按字号近似 0.55~0.7 cm
        """
        if not text:
            return Cm(0)
        # 每行字符估算
        per_line = 30
        if font_pt >= 20:
            per_line = 26
        elif font_pt >= 18:
            per_line = 28
        else:
            per_line = 32
        explicit_lines = text.count('\n') + text.count('\r')
        approx_lines = (len(text.replace('\n','').replace('\r','')) + per_line - 1) // per_line
        total_lines = explicit_lines + approx_lines
        # 行高估算
        line_cm = 0.62
        if font_pt >= 20:
            line_cm = 0.68
        height_cm = max(min_cm, min(max_cm, total_lines * line_cm))
        return Cm(height_cm)


# ============================================
# 辅助函数
# ============================================
def generate_ppt(exam_data, output_path, theme=None):
    """
    便捷函数：生成PPT

    参数:
        exam_data: 解析后的试卷数据
        output_path: 输出文件路径
        theme: PPT主题名称（如 'elegant_orange', 'business_blue' 等）
    返回:
        dict: 生成结果
    """
    generator = PPTGenerator(exam_data, theme=theme)
    return generator.generate(output_path)

