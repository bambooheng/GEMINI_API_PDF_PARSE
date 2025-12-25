"""
测试脚本 - 验证API连接和基本功能
"""
import sys
import os
from pathlib import Path

print("="*60)
print("API连接测试")
print("="*60)

# 测试1: 网络连接
print("\n1. 测试网络连接到Gemini API...")
try:
    import requests
    url = "https://generativelanguage.googleapis.com"
    response = requests.get(url, timeout=10)
    print(f"   ✓ 连接成功: HTTP {response.status_code}")
except Exception as e:
    print(f"   ✗ 连接失败: {e}")
    print("   建议: 检查网络连接和防火墙设置")

# 测试2: 环境变量
print("\n2. 检查API密钥...")
api_key = os.getenv('GEMINI_API_KEY')
if api_key:
    print(f"   ✓ API密钥已设置: {api_key[:10]}...{api_key[-5:]}")
else:
    print("   ✗ 未找到GEMINI_API_KEY环境变量")

# 测试3: 导入模块
print("\n3. 导入解析器模块...")
try:
    from pdf_ocr_parser import GeminiPDFParser
    print("   ✓ 模块导入成功")
    
    # 测试4: 初始化
    print("\n4. 初始化解析器...")
    parser = GeminiPDFParser()
    print(f"   ✓ 初始化成功")
    print(f"   - 模型: {parser.model_name}")
    print(f"   - 最大文件大小: {parser.MAX_FILE_SIZE_MB}MB")
    print(f"   - 最大重试次数: {parser.MAX_RETRIES}")
    print(f"   - 超时时间: 600秒 (10分钟)")
    
except Exception as e:
    print(f"   ✗ 失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("测试完成")
print("="*60)
print("\n建议:")
print("  1. 所有测试通过后，可以尝试解析PDF")
print("  2. 先用小文件（1-2页）测试")
print("  3. 如果连接失败，检查网络和防火墙")
print("="*60)
