# PPT主题系统使用指南

## 概述

Word2PPT系统现在支持5套专业的PPT主题配色方案，用户可以根据不同场景选择合适的主题。

## 可用主题

### 1. 优雅橙 (elegant_orange) [默认]
- **适用场景**: 教育、培训、温馨场合
- **特点**: 温暖优雅、柔和亲切
- **配色**:
  - 主色调: #E67E22 (橙色)
  - 辅助色: #F19486 (淡橙)
  - 背景色: #FDFAF6 (米白)

### 2. 商务蓝 (business_blue)
- **适用场景**: 商务汇报、正式会议
- **特点**: 专业沉稳、值得信赖
- **配色**:
  - 主色调: #2980B9 (深蓝)
  - 辅助色: #3498DB (亮蓝)
  - 背景色: #ECF0F1 (浅蓝灰)

### 3. 现代紫 (modern_purple)
- **适用场景**: 创意展示、设计分享
- **特点**: 时尚现代、富有创意
- **配色**:
  - 主色调: #8E44AD (深紫)
  - 辅助色: #9B59B6 (亮紫)
  - 背景色: #FAF9FC (淡紫)

### 4. 清新绿 (fresh_green)
- **适用场景**: 环保、健康、自然主题
- **特点**: 清新自然、生机勃勃
- **配色**:
  - 主色调: #16A085 (青绿)
  - 辅助色: #1ABC9C (翠绿)
  - 背景色: #F0F9F7 (淡绿)

### 5. 经典红 (classic_red)
- **适用场景**: 重要场合、庆典活动
- **特点**: 喜庆大气、引人注目
- **配色**:
  - 主色调: #C0392B (深红)
  - 辅助色: #E74C3C (亮红)
  - 背景色: #FDF6F5 (淡红)

## 如何使用主题

### 1. Python代码中使用

```python
from generator import PPTGenerator

# 使用默认主题（优雅橙）
generator = PPTGenerator(exam_data)
generator.generate('output.pptx')

# 指定主题
generator = PPTGenerator(exam_data, theme='business_blue')
generator.generate('output.pptx')
```

### 2. API调用中使用

```bash
# 生成PPT时指定主题
curl -X POST http://localhost:5001/api/generate_ppt \
  -F "exam_id=123" \
  -F "theme=business_blue"
```

### 3. 测试不同主题

```python
# 生成不同主题的测试PPT
themes = ['elegant_orange', 'business_blue', 'modern_purple', 'fresh_green', 'classic_red']

for theme in themes:
    generator = PPTGenerator(test_data, theme=theme)
    generator.generate(f'test_{theme}.pptx')
```

## 主题配置详情

每个主题包含以下配置：

### 字体配置
- **标题**: 14号白色加粗
- **题干**: 13号深色加粗
- **选项**: 11号深灰
- **背景文字**: 10号灰色
- **分值/题型**: 11号主题色

### 视觉元素
- **整页背景**: 主题对应的浅色背景
- **标题栏**: 水平渐变（主题色 → 浅主题色）
- **左侧卡片**: 白色卡片带淡边框
- **装饰线**: 主题色竖线
- **占位图**: 主题色渐变

## 自定义主题

如需添加新主题，请编辑 `backend/themes.py` 文件，按照现有格式添加新主题配置。

示例：

```python
"my_custom_theme": {
    "name": "我的主题",
    "description": "主题描述",
    "preview_colors": ["#RRGGBB", "#RRGGBB", "#RRGGBB"],
    "fonts": { ... },
    "colors": { ... },
    "visual_enhancements": { ... },
    "default_placeholder": { ... }
}
```

## 注意事项

1. 主题名称必须与themes.py中定义的键名完全一致
2. 如果指定的主题不存在，系统会自动使用默认主题（优雅橙）
3. 主题配置不会影响PPT的布局结构，只改变颜色和字体
4. 所有主题都支持图片垂直居中、保持宽高比等特性

## 技术支持

如有问题或建议，请联系开发团队。
