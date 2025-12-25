"""
简单的测试脚本，演示如何使用 GeminiPDFParser
"""

from pdf_ocr_parser import GeminiPDFParser
import json

def test_parser():
    """测试解析器基本功能"""
    
    print("="*60)
    print("Gemini PDF OCR 解析器测试")
    print("="*60)
    
    # 初始化解析器
    try:
        parser = GeminiPDFParser()
        print(f"✓ 解析器初始化成功")
        print(f"  API密钥: {parser.api_key[:10]}...{parser.api_key[-5:]}")
        print(f"  模型: {parser.model_name}")
    except ValueError as e:
        print(f"✗ 初始化失败: {e}")
        return
    
    # 输入PDF路径
    pdf_path = input("\n请输入要测试的PDF文件路径: ").strip().strip('"').strip("'")
    
    if not pdf_path:
        print("未输入路径，测试结束")
        return
    
    print(f"\n开始解析: {pdf_path}")
    print("-"*60)
    
    try:
        # 解析PDF
        result = parser.parse_pdf_to_json(
            pdf_path=pdf_path,
            include_thoughts=True  # 包含思考过程以便调试
        )
        
        # 保存结果
        output_file = "test_ocr_result.json"
        parser.save_result_to_file(result, output_file)
        
        # 显示结果摘要
        print("\n" + "="*60)
        print("✓ 解析成功!")
        print("="*60)
        
        print(f"\n📄 文件信息:")
        print(f"  - 源文件: {result['metadata']['source_file']}")
        print(f"  - 文件大小: {result['metadata']['file_size_bytes']:,} bytes")
        
        print(f"\n📝 OCR 结果:")
        print(f"  - Markdown长度: {result['ocr_result']['content_length']:,} 字符")
        
        if 'thought_process' in result['ocr_result']:
            print(f"  - 包含思考过程: 是")
        
        print(f"\n💾 输出文件: {output_file}")
        
        # 显示内容预览
        print("\n" + "="*60)
        print("Markdown 内容预览 (前 800 字符):")
        print("="*60)
        content = result['ocr_result']['markdown_content']
        print(content[:800])
        if len(content) > 800:
            print("\n... (内容已截断)")
        print("="*60)
        
        # 如果有思考过程，显示一部分
        if 'thought_process' in result['ocr_result']:
            print("\n💭 思考过程预览 (前 500 字符):")
            print("-"*60)
            thought = result['ocr_result']['thought_process']
            print(thought[:500])
            if len(thought) > 500:
                print("\n... (内容已截断)")
            print("-"*60)
        
    except FileNotFoundError as e:
        print(f"✗ 文件错误: {e}")
    except Exception as e:
        print(f"✗ 解析失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_parser()
