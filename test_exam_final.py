#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
试卷解析验证测试 - 最终版
基于正确理解的需求编写
"""

import sqlite3
import json
import sys
from typing import List


class QuestionExpected:
    """预期的题目数据"""
    def __init__(self, question_id: str, stem_contains: str,
                 has_question_images: bool = False,
                 question_image_refs: List[str] = None,  # 题目图片应该包含的图表（如["图1"]）
                 has_scoped_bg_text: bool = False,
                 scoped_bg_text_contains: str = None,
                 has_scoped_bg_images: bool = False,
                 scoped_bg_image_refs: List[str] = None,  # 共享背景图表应该包含的图表
                 has_options: bool = True):
        self.question_id = question_id
        self.stem_contains = stem_contains
        self.has_question_images = has_question_images
        self.question_image_refs = question_image_refs or []
        self.has_scoped_bg_text = has_scoped_bg_text
        self.scoped_bg_text_contains = scoped_bg_text_contains
        self.has_scoped_bg_images = has_scoped_bg_images
        self.scoped_bg_image_refs = scoped_bg_image_refs or []
        self.has_options = has_options


# ============================================================================
# 黄浦试卷预期数据（基于正确理解）
# ============================================================================
HUANGPU_EXPECTED = {
    'exam_name': '25-04',
    'sections': {
        '一': {
            'title': '塞罕坝的生态治理',
            'bg_text_contains': '历史上地处河北的塞罕坝',
            'questions': [
                QuestionExpected(
                    question_id='1',
                    stem_contains='图1',
                    has_question_images=True,
                    question_image_refs=['图1'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='历史上地处河北的塞罕坝',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图1'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='2',
                    stem_contains='图1',
                    has_question_images=True,
                    question_image_refs=['图1'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='历史上地处河北的塞罕坝',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图1'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='3',
                    stem_contains='图2',
                    has_question_images=True,
                    question_image_refs=['图2'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='建设初期科研人员发现',
                    has_scoped_bg_images=False,
                    has_options=False  # 需用图中字母填空
                ),
                QuestionExpected(
                    question_id='4',
                    stem_contains='杜鹃种群密度',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='建设初期科研人员发现',
                    has_scoped_bg_images=False,
                    has_options=True
                ),
                QuestionExpected(
                    question_id='5',
                    stem_contains='引入白桦',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='建设初期科研人员发现',
                    has_scoped_bg_images=False,
                    has_options=True
                ),
                QuestionExpected(
                    question_id='6',
                    stem_contains='引诱剂',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='建设初期科研人员发现',
                    has_scoped_bg_images=False,
                    has_options=False
                ),
                QuestionExpected(
                    question_id='7',
                    stem_contains='图3',
                    has_question_images=True,
                    question_image_refs=['图3'],  # 3张子图
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='森林的天然更新',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图3'],
                    has_options=True
                ),
            ]
        },
        '二': {
            'title': '水稻的抗病性',
            'bg_text_contains': '水稻稻瘟病',
            'questions': [
                QuestionExpected(
                    question_id='8',
                    stem_contains='qP',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='水稻稻瘟病',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表1'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='9',
                    stem_contains='qP',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='水稻稻瘟病',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表1'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='10',
                    stem_contains='表1',
                    has_question_images=True,
                    question_image_refs=['表1'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='水稻稻瘟病',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表1'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='11',
                    stem_contains='图4',
                    has_question_images=True,
                    question_image_refs=['图4'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='乙烯是水稻自身产生',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图4'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='12',
                    stem_contains='图4',
                    has_question_images=True,
                    question_image_refs=['图4'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='乙烯是水稻自身产生',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图4'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='13',
                    stem_contains='乙烯的作用',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='乙烯是水稻自身产生',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图4'],
                    has_options=True
                ),
            ]
        },
        '三': {
            'title': '短期轻度压力的调节',
            'bg_text_contains': '应激状态下',
            'questions': [
                QuestionExpected(
                    question_id='14',
                    stem_contains='下丘脑-垂体-肾上腺',
                    has_question_images=True,
                    question_image_refs=['图5'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='应激状态下',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图5'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='15',
                    stem_contains='图5',
                    has_question_images=True,
                    question_image_refs=['图5'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='应激状态下',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图5'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='16',
                    stem_contains='图5',
                    has_question_images=True,
                    question_image_refs=['图5'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='应激状态下',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图5'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='17',
                    stem_contains='IL-22',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='应激状态下',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图5'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='18',
                    stem_contains='cFos',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='应激状态下',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图5'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='19',
                    stem_contains='表2',
                    has_question_images=True,
                    question_image_refs=['表2'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='IL-22的抗抑郁作用',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表2', '图6'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='20',
                    stem_contains='图6',
                    has_question_images=True,
                    question_image_refs=['图6', '表2'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='IL-22的抗抑郁作用',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表2', '图6'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='21',
                    stem_contains='抗生素',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='IL-22的抗抑郁作用',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['表2', '图6'],
                    has_options=False
                ),
            ]
        },
        '四': {
            'title': '脂肪酸代谢与人体健康',
            'bg_text_contains': '脂肪酸是',
            'questions': [
                QuestionExpected(
                    question_id='22',
                    stem_contains='图7',
                    has_question_images=True,
                    question_image_refs=['图7'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='脂肪酸是',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图7'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='23',
                    stem_contains='CACT',
                    has_question_images=True,
                    question_image_refs=['图7'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='脂肪酸是',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图7'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='24',
                    stem_contains='图8',
                    has_question_images=True,
                    question_image_refs=['图8'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='VLCAD',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图8'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='25',
                    stem_contains='VLCADD患者',
                    has_question_images=True,
                    question_image_refs=['图8'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='VLCAD',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图8'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='26',
                    stem_contains='1349',
                    has_question_images=True,
                    question_image_refs=['图9', '表3'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='基因测序',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图9', '表3'],
                    has_options=False
                ),
                QuestionExpected(
                    question_id='27',
                    stem_contains='卵原细胞',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='基因测序',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图9', '表3'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='28',
                    stem_contains='LBP',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='枸杞多糖',
                    has_scoped_bg_images=False,
                    has_options=True
                ),
                QuestionExpected(
                    question_id='29',
                    stem_contains='VLCADD患者应避免',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='枸杞多糖',
                    has_scoped_bg_images=False,
                    has_options=False
                ),
                QuestionExpected(
                    question_id='30',
                    stem_contains='保护碱基',
                    has_question_images=True,
                    question_image_refs=['图10'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='紫杉醇',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图10'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='31',
                    stem_contains='步骤I',
                    has_question_images=True,
                    question_image_refs=['图10'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='紫杉醇',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图10'],
                    has_options=False
                ),
                QuestionExpected(
                    question_id='32',
                    stem_contains='步骤Ⅲ',
                    has_question_images=True,
                    question_image_refs=['图10'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='紫杉醇',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图10'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='33',
                    stem_contains='提升',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='紫杉醇',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图10'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='34',
                    stem_contains='内生微生物',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='内生微生物',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图11'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='35',
                    stem_contains='图11',
                    has_question_images=True,
                    question_image_refs=['图11'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='内生微生物',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图11'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='36',
                    stem_contains='反应器',
                    has_question_images=True,
                    question_image_refs=['图11'],
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='内生微生物',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图11'],
                    has_options=True
                ),
                QuestionExpected(
                    question_id='37',
                    stem_contains='产业化',
                    has_question_images=False,
                    has_scoped_bg_text=True,
                    scoped_bg_text_contains='内生微生物',
                    has_scoped_bg_images=True,
                    scoped_bg_image_refs=['图11'],
                    has_options=True
                ),
            ]
        }
    }
}


def validate_exam(db_path='database/word2ppt.db'):
    """验证试卷"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    bugs = []
    
    # 获取试卷
    cursor.execute("SELECT id FROM exams WHERE name LIKE ? ORDER BY id DESC LIMIT 1",
                  (f"%{HUANGPU_EXPECTED['exam_name']}%",))
    exam = cursor.fetchone()
    
    if not exam:
        print(f"❌ 未找到试卷：{HUANGPU_EXPECTED['exam_name']}")
        return bugs
    
    exam_id = exam[0]
    print(f"\n{'='*80}")
    print(f"验证黄浦试卷（Exam ID: {exam_id}）")
    print(f"{'='*80}")
    
    # 验证每个section
    for section_num, section_data in HUANGPU_EXPECTED['sections'].items():
        print(f"\n【大题{section_num}：{section_data['title']}】")
        
        cursor.execute("""
            SELECT id, background_text
            FROM sections
            WHERE exam_id = ? AND section_number = ?
        """, (exam_id, section_num))
        
        section = cursor.fetchone()
        if not section:
            bugs.append(f"❌ 大题{section_num}不存在")
            continue
        
        section_id, bg_text = section
        
        # 验证section背景
        if section_data['bg_text_contains'] not in (bg_text or ''):
            bugs.append(f"❌ 大题{section_num}背景文本错误")
        else:
            print(f"  ✅ 背景文本正确")
        
        # 验证每个question
        for expected_q in section_data['questions']:
            cursor.execute("""
                SELECT stem, options, images, scoped_background_text, scoped_background_images
                FROM questions
                WHERE section_id = ? AND question_id = ?
            """, (section_id, expected_q.question_id))
            
            q = cursor.fetchone()
            if not q:
                bugs.append(f"❌ 题{expected_q.question_id}不存在")
                continue
            
            stem, options, images, scoped_bg_text, scoped_bg_images = q
            
            # 验证题干
            if expected_q.stem_contains not in (stem or ''):
                bugs.append(f"❌ 题{expected_q.question_id}题干错误")
            
            # 验证题目图片
            q_imgs = json.loads(images) if images else []
            if expected_q.has_question_images:
                if len(q_imgs) == 0:
                    bugs.append(f"❌ 题{expected_q.question_id}缺少题目图片")
                    print(f"  ❌ 题{expected_q.question_id}缺少题目图片")
                else:
                    print(f"  ✅ 题{expected_q.question_id}有题目图片（{len(q_imgs)}张）")
            
            # 验证共享背景文本
            if expected_q.has_scoped_bg_text:
                if not scoped_bg_text or expected_q.scoped_bg_text_contains not in scoped_bg_text:
                    bugs.append(f"❌ 题{expected_q.question_id}共享背景文本错误")
                    print(f"  ❌ 题{expected_q.question_id}共享背景文本错误")
                else:
                    print(f"  ✅ 题{expected_q.question_id}有共享背景文本")
            
            # 验证共享背景图表
            scoped_imgs = json.loads(scoped_bg_images) if scoped_bg_images else []
            if expected_q.has_scoped_bg_images:
                if len(scoped_imgs) == 0:
                    bugs.append(f"❌ 题{expected_q.question_id}缺少共享背景图表")
                    print(f"  ❌ 题{expected_q.question_id}缺少共享背景图表")
                else:
                    print(f"  ✅ 题{expected_q.question_id}有共享背景图表（{len(scoped_imgs)}张）")
            
            # 验证选项
            opts = json.loads(options) if options else []
            if expected_q.has_options and len(opts) == 0:
                bugs.append(f"⚠️  题{expected_q.question_id}缺少选项")
    
    conn.close()
    return bugs


def main():
    """主函数"""
    bugs = validate_exam()
    
    print(f"\n{'='*80}")
    print("测试结果")
    print(f"{'='*80}")
    
    if not bugs:
        print("✅ 所有测试通过！")
        return 0
    else:
        print(f"发现 {len(bugs)} 个问题：")
        for i, bug in enumerate(bugs, 1):
            print(f"{i}. {bug}")
        
        # 保存到文件
        with open('Bug清单-最终版.txt', 'w', encoding='utf-8') as f:
            f.write(f"黄浦试卷Bug清单\n")
            f.write(f"{'='*80}\n\n")
            for i, bug in enumerate(bugs, 1):
                f.write(f"{i}. {bug}\n")
        
        print(f"\n📄 Bug清单已保存到: Bug清单-最终版.txt")
        return 1


if __name__ == "__main__":
    sys.exit(main())

