#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
松江试卷解析验证 - 自动从《松江试卷.md》提取期望并对照数据库
"""
import re
import os
import json
import sqlite3
from typing import Dict, Any

ROOT = os.path.dirname(__file__)
DB_PATH = os.path.join(ROOT, 'database', 'word2ppt.db')
MD_PATH = os.path.join(ROOT, '松江试卷.md')

QUESTION_RE = re.compile(r'^###\s*题(\d+)', re.M)
FIELD_RE = re.compile(r'^-\s*[*\uFF0A\u2022\-\s]*([\u4e00-\u9fa5A-Za-z0-9_（）\(\)]+)\s*:\s*(.+)$')


def parse_expectations(md_text: str) -> Dict[str, Dict[str, Any]]:
    """从MD提取每题的期望：是否有题图、是否有共享背景文本、是否有共享背景图"""
    expectations: Dict[str, Dict[str, Any]] = {}
    lines = md_text.splitlines()
    cur_qid = None
    for line in lines:
        m_q = QUESTION_RE.match(line.strip())
        if m_q:
            cur_qid = m_q.group(1)
            expectations[cur_qid] = {
                'has_question_images': None,
                'has_scoped_bg_text': None,
                'has_scoped_bg_images': None,
            }
            continue
        if cur_qid is None:
            continue
        t = line.strip()
        if t.startswith('- **题目图片**') or t.startswith('- 题目图片'):
            has_img = ('有' in t) and ('无' not in t.split('有',1)[0])
            expectations[cur_qid]['has_question_images'] = has_img
        elif t.startswith('- **共享背景文本**') or t.startswith('- 共享背景文本'):
            has_bg_text = ('无' not in t)
            expectations[cur_qid]['has_scoped_bg_text'] = has_bg_text
        elif t.startswith('- **共享背景图表**') or t.startswith('- 共享背景图表'):
            has_bg_imgs = ('有' in t) and ('无' not in t.split('有',1)[0])
            expectations[cur_qid]['has_scoped_bg_images'] = has_bg_imgs
    # 填充缺省
    for qid, e in expectations.items():
        for k in ('has_question_images','has_scoped_bg_text','has_scoped_bg_images'):
            if e[k] is None:
                e[k] = False
    return expectations


def find_songjiang_exam_id(cur) -> int:
    cur.execute("SELECT id,name,title FROM exams ORDER BY id DESC LIMIT 20")
    for row in cur.fetchall():
        if any(('松江' in (row[i] or '')) for i in (1,2)):
            return row[0]
    # 兜底：返回最新一份
    cur.execute("SELECT id FROM exams ORDER BY id DESC LIMIT 1")
    r = cur.fetchone()
    return r[0] if r else None


def validate():
    bugs = []
    if not os.path.exists(MD_PATH):
        print(f"❌ 未找到 {MD_PATH}")
        return [f"未找到 {MD_PATH}"]
    md = open(MD_PATH,'r',encoding='utf-8').read()
    exp = parse_expectations(md)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    exam_id = find_songjiang_exam_id(cur)
    if not exam_id:
        conn.close()
        return ["未在数据库找到松江试卷"]

    # 获取所有题
    cur.execute("SELECT id, section_id, question_id, images, scoped_background_text, scoped_background_images FROM questions WHERE section_id IN (SELECT id FROM sections WHERE exam_id=?) ORDER BY section_id, CAST(question_id AS INTEGER)", (exam_id,))
    rows = cur.fetchall()
    db_map: Dict[str, Dict[str, Any]] = {}
    for _, _, qid, images, scoped_text, scoped_imgs in rows:
        db_map[str(qid)] = {
            'has_question_images': len(json.loads(images) if images else []) > 0,
            'has_scoped_bg_text': bool(scoped_text and scoped_text.strip()),
            'has_scoped_bg_images': len(json.loads(scoped_imgs) if scoped_imgs else []) > 0,
        }

    # 对比
    for qid, e in exp.items():
        if qid not in db_map:
            bugs.append(f"题{qid}不存在于数据库")
            continue
        d = db_map[qid]
        for k in ('has_question_images','has_scoped_bg_text','has_scoped_bg_images'):
            if bool(d[k]) != bool(e[k]):
                human = {
                    'has_question_images':'题目图片存在性',
                    'has_scoped_bg_text':'共享背景文本存在性',
                    'has_scoped_bg_images':'共享背景图表存在性',
                }[k]
                bugs.append(f"题{qid} {human}不符：期望{e[k]} 实际{d[k]}")

    conn.close()
    return bugs


if __name__ == '__main__':
    bugs = validate()
    if not bugs:
        print('✅ 松江试卷：所有检查通过')
        raise SystemExit(0)
    print(f"发现 {len(bugs)} 个问题：")
    for i, b in enumerate(bugs,1):
        print(f"{i}. {b}")
    with open(os.path.join(ROOT,'Songjiang_Bug清单.txt'),'w',encoding='utf-8') as f:
        f.write("松江试卷Bug清单\n\n")
        for i, b in enumerate(bugs,1):
            f.write(f"{i}. {b}\n")
    print("📄 已输出 Songjiang_Bug清单.txt")

