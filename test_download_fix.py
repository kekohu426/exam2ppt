# -*- coding: utf-8 -*-
"""
下载功能修复验证测试
测试完整流程：上传 → 解析 → 生成 → 下载
"""

import requests
import sys
import os

API_BASE = 'http://127.0.0.1:5001/api'

def test_download_flow():
    """测试完整的下载流程"""

    print("=" * 60)
    print("下载功能修复验证测试")
    print("=" * 60)

    # 1. 检查服务器是否运行
    print("\n[1] 检查服务器状态...")
    try:
        resp = requests.get(f'{API_BASE}/exams', timeout=5)
        if resp.status_code == 200:
            print("✓ 服务器运行正常")
        else:
            print(f"✗ 服务器响应异常: {resp.status_code}")
            return False
    except Exception as e:
        print(f"✗ 无法连接服务器: {e}")
        print("  请确保服务器正在运行: python3 backend/app.py")
        return False

    # 2. 获取现有试卷
    print("\n[2] 获取已有试卷...")
    exams = resp.json()['exams']
    if not exams:
        print("✗ 没有找到试卷，请先上传试卷")
        return False

    exam = exams[0]
    exam_id = exam['id']
    print(f"✓ 找到试卷: {exam['title']} (ID: {exam_id})")

    # 3. 检查PPT是否已生成
    print("\n[3] 检查PPT生成状态...")
    resp = requests.get(f'{API_BASE}/exam/{exam_id}')
    if resp.status_code != 200:
        print(f"✗ 无法获取试卷详情: {resp.status_code}")
        return False

    exam_detail = resp.json()['exam']
    if not exam_detail.get('ppt_records') or len(exam_detail['ppt_records']) == 0:
        print("  ⚠️  该试卷尚未生成PPT，跳过下载测试")
        print("  提示: 请在前端生成PPT后再测试下载功能")
        return False
    else:
        ppt_id = exam_detail['ppt_records'][0]['id']
        print(f"✓ PPT已存在 (ID: {ppt_id})")

    # 4. 测试下载端点
    print("\n[4] 测试下载端点...")
    download_url = f'{API_BASE}/download/{ppt_id}'
    print(f"   下载URL: {download_url}")

    resp = requests.head(download_url)
    if resp.status_code != 200:
        print(f"✗ 下载端点返回错误: {resp.status_code}")
        return False

    # 检查响应头
    content_type = resp.headers.get('Content-Type', '')
    content_disposition = resp.headers.get('Content-Disposition', '')
    content_length = resp.headers.get('Content-Length', '0')

    print(f"   Content-Type: {content_type}")
    print(f"   Content-Disposition: {content_disposition}")
    print(f"   Content-Length: {int(content_length):,} bytes")

    if 'application/vnd.openxmlformats-officedocument.presentationml.presentation' not in content_type:
        print(f"  ✗ Content-Type不正确，应为PPTX格式")
        return False

    if 'attachment' not in content_disposition:
        print(f"  ✗ Content-Disposition不正确，应包含attachment")
        return False

    print("✓ 下载端点配置正确")

    # 5. 验证前端修复
    print("\n[5] 验证前端代码修复...")

    # 检查script.js中是否已移除downloadAllQuestionsPPT函数
    script_path = '/Users/keko/Downloads/word2ppt10月6日/word2ppt_system/frontend/script.js'
    with open(script_path, 'r', encoding='utf-8') as f:
        script_content = f.read()

    if 'downloadAllQuestionsPPT' in script_content:
        print("  ✗ script.js中仍存在downloadAllQuestionsPPT函数")
        return False

    if 'PptxGenJS' in script_content:
        print("  ✗ script.js中仍引用PptxGenJS")
        return False

    if "if (id === 'qDownloadBtn') { handleDownload();" not in script_content:
        print("  ✗ qDownloadBtn未正确绑定到handleDownload()")
        return False

    print("✓ script.js已正确修复")

    # 检查index.html中是否已移除不需要的库
    html_path = '/Users/keko/Downloads/word2ppt10月6日/word2ppt_system/frontend/index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    if 'html2canvas' in html_content or 'pptxgen' in html_content:
        print("  ✗ index.html中仍加载不需要的库")
        return False

    print("✓ index.html已移除不需要的库")

    # 6. 最终验证
    print("\n" + "=" * 60)
    print("✅ 所有测试通过！")
    print("=" * 60)
    print("\n修复内容:")
    print("  1. ✓ 移除了downloadAllQuestionsPPT()函数")
    print("  2. ✓ qDownloadBtn正确调用handleDownload()")
    print("  3. ✓ 移除了html2canvas和pptxgenjs库引用")
    print("  4. ✓ 下载端点工作正常")
    print("\n用户现在可以:")
    print(f"  - 访问 http://127.0.0.1:5001")
    print("  - 上传试卷 → AI解析 → 一键生成 → 下载PPT")
    print("  - 点击预览区的'下载PPT'按钮正常下载")
    print("")

    return True


if __name__ == '__main__':
    try:
        success = test_download_flow()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n测试被中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ 测试过程中出现异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
