# -*- coding: utf-8 -*-
"""
一键启动脚本
自动安装依赖并启动Web服务器
"""

import subprocess
import sys
import os


def print_header():
    """打印欢迎信息"""
    print("\n" + "="*70)
    print("   试卷转PPT系统 v1.0")
    print("   专为K12教师打造的智能试卷解析与PPT生成工具")
    print("="*70 + "\n")


def check_python_version():
    """检查Python版本"""
    print("检查Python版本...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("✗ 需要Python 3.8或更高版本")
        print(f"  当前版本: Python {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✓ Python版本: {version.major}.{version.minor}.{version.micro}\n")
    return True


def install_dependencies():
    """安装依赖包"""
    print("检查并安装依赖包...")
    print("-" * 70)
    
    try:
        # 检查是否已安装依赖
        try:
            import flask
            import flask_sqlalchemy
            import docx
            import pptx
            print("✓ 依赖包已安装\n")
            return True
        except ImportError:
            pass
        
        # 安装依赖
        print("正在安装依赖包（首次运行需要几分钟）...")
        subprocess.check_call([
            sys.executable, 
            '-m', 
            'pip', 
            'install', 
            '-r', 
            'requirements.txt',
            '-q'  # 安静模式
        ])
        print("✓ 依赖包安装完成\n")
        return True
        
    except subprocess.CalledProcessError:
        print("✗ 依赖包安装失败")
        print("  请手动运行: pip install -r requirements.txt")
        return False


def start_server():
    """启动Web服务器"""
    print("="*70)
    print("启动Web服务器...")
    print("="*70)
    print("\n📍 访问地址: http://localhost:5000")
    print("💡 提示: 按 Ctrl+C 停止服务器\n")
    print("-"*70 + "\n")
    
    try:
        # 切换到backend目录
        os.chdir(os.path.join(os.path.dirname(__file__), 'backend'))
        
        # 启动Flask应用
        subprocess.call([sys.executable, 'app.py'])
        
    except KeyboardInterrupt:
        print("\n\n" + "="*70)
        print("服务器已停止")
        print("="*70)


def main():
    """主函数"""
    # 切换到脚本所在目录
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # 打印欢迎信息
    print_header()
    
    # 检查Python版本
    if not check_python_version():
        sys.exit(1)
    
    # 安装依赖
    if not install_dependencies():
        sys.exit(1)
    
    # 启动服务器
    start_server()


if __name__ == '__main__':
    main()


