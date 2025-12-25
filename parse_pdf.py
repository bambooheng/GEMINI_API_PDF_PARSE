"""
便捷的PDF解析脚本 - 直接指定文件路径
"""
import sys
import os
import json
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pdf_ocr_parser import GeminiPDFParser
from structured_parser import parse_pdf_structured


def parse_single_file(
    pdf_path: str,
    output_dir: str = "./output",
    include_thoughts: bool = False,
    structured: bool = False
):
    """
    解析单个PDF文件
    
    Args:
        pdf_path: PDF文件路径
        output_dir: 输出目录
        include_thoughts: 是否包含思考过程
        structured: 是否生成结构化JSON输出（包含布局和交易数据）
    """
    # 初始化解析器
    parser = GeminiPDFParser()
    
    print("="*60)
    print(f"PDF OCR 解析")
    print("="*60)
    print(f"模型: {parser.model_name}")
    print(f"源文件: {pdf_path}")
    print(f"输出目录: {output_dir}")
    if structured:
        print(f"解析模式: 结构化 (包含布局、bbox、交易数据)")
    else:
        print(f"解析模式: 标准 (仅Markdown)")
    print("="*60)
    print()
    
    # 创建输出目录
    output_path_obj = Path(output_dir)
    output_path_obj.mkdir(parents=True, exist_ok=True)
    
    # 解析PDF
    print("开始解析...")
    result = parser.parse_pdf_to_json(
        pdf_path=pdf_path,
        include_thoughts=include_thoughts
    )
    
    # 生成输出文件路径
    pdf_name = Path(pdf_path).stem
    output_file = output_path_obj / f"{pdf_name}_ocr_result.json"
    
    # 保存OCR结果
    parser.save_result_to_file(result, str(output_file))
    
    # 如果启用结构化解析
    structured_output_file = None
    if structured:
        print("\n正在进行结构化解析...")
        try:
            structured_result = parse_pdf_structured(pdf_path, result)
            structured_output_file = output_path_obj / f"{pdf_name}_structured.json"
            
            with open(structured_output_file, 'w', encoding='utf-8') as f:
                json.dump(structured_result, f, ensure_ascii=False, indent=2)
            
            print(f"✓ 结构化数据已保存到: {structured_output_file}")
            
            # 打印结构化解析摘要
            print("\n📊 结构化解析摘要:")
            print("-"*60)
            metadata = structured_result.get("metadata", {})
            print(f"  银行: {metadata.get('bank', 'N/A')}")
            print(f"  账号: {metadata.get('account_number', 'N/A')}")
            print(f"  客户号: {metadata.get('client_number', 'N/A')}")
            print(f"  周期: {metadata.get('period', 'N/A')}")
            print(f"  总页数: {metadata.get('total_pages', 'N/A')}")
            
            structured_data = structured_result.get("structured_data", {})
            account_summary = structured_data.get("account_summary", {})
            transactions = account_summary.get("transactions", [])
            
            print(f"\n  总交易数: {len(transactions)}")
            print(f"  借记交易: {account_summary.get('transaction_count_debit', 0)}")
            print(f"  贷记交易: {account_summary.get('transaction_count_credit', 0)}")
            print(f"  期初余额: {account_summary.get('initial_balance', 'N/A')}")
            print(f"  期末余额: {account_summary.get('final_balance', 'N/A')}")
            
            validation = structured_result.get("validation_metrics", {})
            print(f"\n  提取完整性: {validation.get('extraction_completeness', 'N/A')}%")
            print(f"  元数据完整性: {validation.get('metadata_completeness', 'N/A')}%")
            print(f"  交易完整性: {validation.get('transaction_completeness', 'N/A')}%")
            print("-"*60)
            
        except Exception as e:
            print(f"⚠ 结构化解析失败: {e}")
            import traceback
            traceback.print_exc()
    
    # 打印结果
    print("\n" + "="*60)
    print("✓ 解析完成!")
    print("="*60)
    print(f"源文件: {result['metadata']['source_file']}")
    print(f"文件大小: {result['metadata']['file_size_bytes']:,} bytes")
    print(f"Markdown长度: {result['ocr_result']['content_length']:,} characters")
    print(f"OCR输出文件: {output_file.absolute()}")
    if structured_output_file:
        print(f"结构化输出文件: {structured_output_file.absolute()}")
    print("="*60)
    
    # 内容预览
    if not structured:  # 仅在非结构化模式显示Markdown预览
        print("\n📝 Markdown内容预览 (前600字符):")
        print("-"*60)
        content = result['ocr_result']['markdown_content']
        print(content[:600])
        if len(content) > 600:
            print("\n... (内容已截断)")
        print("-"*60)
    
    return output_file, structured_output_file


if __name__ == "__main__":
    import argparse
    
    arg_parser = argparse.ArgumentParser(
        description="PDF OCR解析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 标准解析 (仅Markdown)
  python parse_pdf.py "D:\\docs\\sample.pdf"
  
  # 结构化解析 (包含布局、bbox、交易数据)
  python parse_pdf.py "D:\\docs\\sample.pdf" --structured
  
  # 指定输出目录
  python parse_pdf.py "D:\\docs\\sample.pdf" --output ./my_output --structured
        """
    )
    
    arg_parser.add_argument(
        'pdf_file',
        help='PDF文件路径'
    )
    
    arg_parser.add_argument(
        '--output', '-o',
        default='./output',
        help='输出目录 (默认: ./output)'
    )
    
    arg_parser.add_argument(
        '--structured', '-s',
        action='store_true',
        help='启用结构化解析 (提取布局、bbox、交易数据)'
    )
    
    arg_parser.add_argument(
        '--include-thoughts',
        action='store_true',
        help='包含Gemini思考过程'
    )
    
    args = arg_parser.parse_args()
    
    try:
        parse_single_file(
            pdf_path=args.pdf_file,
            output_dir=args.output,
            include_thoughts=args.include_thoughts,
            structured=args.structured
        )
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

