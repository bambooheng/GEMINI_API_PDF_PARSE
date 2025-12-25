"""
简单验证脚本 - 测试模块是否可以正常导入和初始化
"""
import sys
import os

print("="*60)
print("PDF OCR Parser 验证测试")
print("="*60)

# 测试1: 检查Python版本
print(f"\n✓ Python版本: {sys.version}")

# 测试2: 检查环境变量
api_key = os.getenv('GEMINI_API_KEY')
if api_key:
    print(f"✓ API密钥已设置: {api_key[:10]}...{api_key[-5:]}")
else:
    print("✗ 警告: 未找到GEMINI_API_KEY环境变量")

# 测试3: 导入模块
try:
    from pdf_ocr_parser import GeminiPDFParser
    print("✓ 成功导入 GeminiPDFParser")
except ImportError as e:
    print(f"✗ 导入失败: {e}")
    sys.exit(1)

# 测试4: 初始化解析器
try:
    parser = GeminiPDFParser()
    print("✓ 成功初始化解析器")
    print(f"  - 模型: {parser.model_name}")
    print(f"  - API密钥: {parser.api_key[:10]}...{parser.api_key[-5:]}")
except Exception as e:
    print(f"✗ 初始化失败: {e}")
    sys.exit(1)

print("\n" + "="*60)
print("✓ 所有验证测试通过!")
print("="*60)
print("\n代码可以正常使用，请运行以下命令进行实际PDF解析:")
print("  python test_parser.py")
print("或者:")
print("  python pdf_ocr_parser.py")
