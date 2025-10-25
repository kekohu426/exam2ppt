# -*- coding: utf-8 -*-
"""
全面功能测试脚本
系统性测试所有功能，收集所有bug
"""

import requests
import json
import time
from pathlib import Path

BASE_URL = "http://localhost:5001"

bugs_found = []

def test_api(name, url, method="GET", **kwargs):
    """测试API端点"""
    try:
        print(f"\n{'='*60}")
        print(f"测试: {name}")
        print(f"{'='*60}")

        if method == "GET":
            response = requests.get(url, **kwargs)
        elif method == "POST":
            response = requests.post(url, **kwargs)

        print(f"状态码: {response.status_code}")

        # 尝试解析JSON
        try:
            data = response.json()
            print(f"响应: {json.dumps(data, ensure_ascii=False, indent=2)[:500]}")
            return response, data
        except:
            print(f"响应(非JSON): {response.text[:200]}")
            return response, None

    except Exception as e:
        bug = f"[BUG] {name}: {str(e)}"
        print(f"\n❌ {bug}")
        bugs_found.append(bug)
        return None, None


def main():
    print("\n" + "="*80)
    print("开始全面功能测试")
    print("="*80)

    # 1. 测试基础API
    print("\n\n【阶段1】基础API测试")
    test_api("根路径", f"{BASE_URL}/")
    test_api("试卷列表", f"{BASE_URL}/api/exams")

    # 2. 测试试卷详情
    print("\n\n【阶段2】试卷详情测试")
    resp, data = test_api("试卷15详情", f"{BASE_URL}/api/exam/15")
    if data and data.get('success'):
        sections = data.get('sections', [])
        print(f"\n✓ 大题数: {len(sections)}")
        for sec in sections[:2]:  # 只打印前2个
            print(f"  - {sec.get('number')}、{sec.get('title')}")

    # 3. 测试报告生成
    print("\n\n【阶段3】报告生成测试")
    resp, _ = test_api("生成报告", f"{BASE_URL}/api/exam/15/report")
    if resp and resp.status_code == 200:
        report_lines = resp.text.split('\n')
        print(f"✓ 报告行数: {len(report_lines)}")
        print(f"✓ 前10行:")
        for line in report_lines[:10]:
            print(f"  {line}")

    # 4. 测试诊断API
    print("\n\n【阶段4】诊断API测试")
    test_api("诊断exam 15", f"{BASE_URL}/api/debug/diagnose/15")

    # 5. 测试图片API
    print("\n\n【阶段5】图片API测试")
    import base64
    test_path = "/Users/keko/Downloads/word2ppt10月6日/word2ppt_system/uploads/parsed_images/img_4aee362ee740476b84c18d72cbe795f5_5.png"
    encoded_path = base64.b64encode(test_path.encode()).decode()
    resp, _ = test_api("图片获取", f"{BASE_URL}/api/image?path={encoded_path}")
    if resp and resp.status_code == 200:
        print(f"✓ 图片大小: {len(resp.content)} bytes")

    # 6. 测试PPT下载
    print("\n\n【阶段6】PPT下载测试")
    resp, data = test_api("PPT列表", f"{BASE_URL}/api/exams")
    if data and data.get('exams'):
        exam = data['exams'][0]
        if exam.get('ppt'):
            ppt_id = exam['ppt']['id']
            resp, _ = test_api(f"下载PPT {ppt_id}", f"{BASE_URL}/api/download/{ppt_id}")
            if resp and resp.status_code == 200:
                print(f"✓ PPT大小: {len(resp.content)} bytes")

    # 7. 数据库一致性检查
    print("\n\n【阶段7】数据库一致性检查")
    resp, data = test_api("试卷15详情(再次)", f"{BASE_URL}/api/exam/15")
    if data and data.get('success'):
        sections = data.get('sections', [])
        total_questions = sum(len(s.get('questions', [])) for s in sections)
        print(f"✓ 总题数: {total_questions}")

        # 检查每个题目的图表
        questions_with_images = 0
        questions_with_background = 0
        for sec in sections:
            for q in sec.get('questions', []):
                if q.get('images') or q.get('tables'):
                    questions_with_images += 1
                if q.get('scoped_background_images'):
                    questions_with_background += 1

        print(f"✓ 有图表的题目: {questions_with_images}")
        print(f"✓ 有共享背景图表的题目: {questions_with_background}")

    # 8. 前端页面测试
    print("\n\n【阶段8】前端页面测试")
    resp, _ = test_api("首页", f"{BASE_URL}/")
    if resp and resp.status_code == 200:
        if '<!DOCTYPE html>' in resp.text or '<html' in resp.text:
            print("✓ 首页HTML正常")
        else:
            bug = "[BUG] 首页返回非HTML内容"
            print(f"❌ {bug}")
            bugs_found.append(bug)

    resp, _ = test_api("调试页面", f"{BASE_URL}/debug.html")
    if resp and resp.status_code == 200:
        if '<!DOCTYPE html>' in resp.text or '<html' in resp.text:
            print("✓ 调试页面HTML正常")
        else:
            bug = "[BUG] 调试页面返回非HTML内容"
            print(f"❌ {bug}")
            bugs_found.append(bug)

    # 总结
    print("\n\n" + "="*80)
    print("测试完成")
    print("="*80)

    if bugs_found:
        print(f"\n❌ 发现 {len(bugs_found)} 个问题:")
        for i, bug in enumerate(bugs_found, 1):
            print(f"  {i}. {bug}")
    else:
        print("\n✅ 未发现明显问题")

    print("\n")


if __name__ == '__main__':
    main()
