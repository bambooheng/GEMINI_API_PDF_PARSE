import requests
import json
import os
import base64
import time
from pathlib import Path
from typing import Dict, Any, Optional


class GeminiPDFParser:
    """使用Gemini-3-flash-preview模型进行PDF OCR解析"""
    
    # API限制
    MAX_FILE_SIZE_MB = 20  # Gemini API建议的最大文件大小（MB）
    MAX_RETRIES = 3  # 最大重试次数
    RETRY_DELAY = 2  # 重试延迟（秒）
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化解析器
        
        Args:
            api_key: Gemini API密钥，如果不提供则从环境变量GEMINI_API_KEY读取
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("未找到API密钥。请设置环境变量GEMINI_API_KEY或直接传入api_key参数")
        
        self.model_name = "gemini-3-flash-preview"
        self.base_url = "https://api.vectorengine.ai/v1beta"
        
        # OCR解析提示词
        self.ocr_prompt = """Convert the following document to markdown.
Return only the markdown with no explanation text. Do not include delimiters like ```markdown or ```html.

RULES:
  - You must include all information on the page. Do not exclude headers, footers, or subtext.
  - Return tables in an HTML format.
  - Charts & infographics must be interpreted to a markdown format. Prefer table format when applicable.
  - Prefer using ☐ and ☑ for check boxes."""
    
    def encode_pdf_to_base64(self, pdf_path: str) -> str:
        """
        将PDF文件编码为base64字符串
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            base64编码的字符串
        """
        with open(pdf_path, 'rb') as pdf_file:
            return base64.b64encode(pdf_file.read()).decode('utf-8')
    
    def check_file_size(self, pdf_path: str) -> None:
        """
        检查PDF文件大小是否在允许范围内
        
        Args:
            pdf_path: PDF文件路径
            
        Raises:
            ValueError: 如果文件过大
        """
        file_size_bytes = os.path.getsize(pdf_path)
        file_size_mb = file_size_bytes / (1024 * 1024)
        
        if file_size_mb > self.MAX_FILE_SIZE_MB:
            raise ValueError(
                f"PDF文件过大: {file_size_mb:.2f}MB (最大: {self.MAX_FILE_SIZE_MB}MB)\n"
                f"建议：\n"
                f"  1. 压缩PDF文件\n"
                f"  2. 拆分为多个较小的文件\n"
                f"  3. 减少PDF页数"
            )
        
        print(f"✓ 文件大小检查通过: {file_size_mb:.2f}MB")
    
    def call_gemini_with_pdf(self, pdf_path: str, retry_count: int = 0) -> Dict[str, Any]:
        """
        调用Gemini API进行PDF OCR解析（支持重试）
        
        Args:
            pdf_path: PDF文件路径
            retry_count: 当前重试次数
            
        Returns:
            API响应的完整内容
        """
        # 编码PDF文件
        pdf_base64 = self.encode_pdf_to_base64(pdf_path)
        
        # 构建API URL
        url = f"{self.base_url}/models/{self.model_name}:generateContent?key={self.api_key}"
        
        # 构建请求头
        headers = {"Content-Type": "application/json"}
        
        # 构建请求数据
        data = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": self.ocr_prompt
                        },
                        {
                            "inline_data": {
                                "mime_type": "application/pdf",
                                "data": pdf_base64
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "thinking_config": {
                    "include_thoughts": True
                }
            }
        }
        
        # 发送请求
        try:
            if retry_count > 0:
                print(f"正在重试 ({retry_count}/{self.MAX_RETRIES})...")
            else:
                print(f"正在调用Gemini API解析PDF...")
            
            response = requests.post(url, headers=headers, json=data, timeout=600)  # 增加超时时间到10分钟
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:  # Rate limit
                if retry_count < self.MAX_RETRIES:
                    wait_time = self.RETRY_DELAY * (retry_count + 1)
                    print(f"⚠ 请求频率限制，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    return self.call_gemini_with_pdf(pdf_path, retry_count + 1)
                else:
                    raise Exception(f"超过最大重试次数。API返回: {response.status_code} - {response.text}")
            else:
                raise Exception(f"API调用失败: {response.status_code} - {response.text}")
                
        except requests.exceptions.ConnectionError as e:
            if retry_count < self.MAX_RETRIES:
                wait_time = self.RETRY_DELAY * (retry_count + 1)
                print(f"⚠ 连接错误，等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                return self.call_gemini_with_pdf(pdf_path, retry_count + 1)
            else:
                raise Exception(
                    f"连接失败（已重试{self.MAX_RETRIES}次）: {str(e)}\n"
                    f"可能原因：\n"
                    f"  1. 文件过大导致上传超时\n"
                    f"  2. 网络不稳定\n"
                    f"  3. API服务暂时不可用\n"
                    f"建议：\n"
                    f"  1. 检查网络连接\n"
                    f"  2. 尝试使用较小的PDF文件\n"
                    f"  3. 稍后再试"
                )
        except requests.exceptions.Timeout as e:
            if retry_count < self.MAX_RETRIES:
                wait_time = self.RETRY_DELAY * (retry_count + 1)
                print(f"⚠ 请求超时，等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                return self.call_gemini_with_pdf(pdf_path, retry_count + 1)
            else:
                raise Exception(
                    f"请求超时（已重试{self.MAX_RETRIES}次）: {str(e)}\n"
                    f"建议：减小PDF文件大小或页数"
                )
        except Exception as e:
            raise Exception(f"请求失败: {str(e)}")
    
    def extract_markdown_from_response(self, response: Dict[str, Any]) -> tuple[str, Optional[str]]:
        """
        从API响应中提取markdown内容和思考过程
        
        Args:
            response: API响应JSON
            
        Returns:
            (markdown_text, thought_text) 元组
        """
        markdown_text = ""
        thought_text = None
        
        try:
            parts = response["candidates"][0]["content"]["parts"]
            
            for part in parts:
                if "text" in part:
                    markdown_text += part["text"]
                elif "thought" in part:
                    thought_text = part["thought"]
                    
        except (KeyError, IndexError) as e:
            raise Exception(f"解析响应失败: {str(e)}")
        
        return markdown_text, thought_text
    
    def parse_pdf_to_json(self, pdf_path: str, include_thoughts: bool = False) -> Dict[str, Any]:
        """
        解析PDF并返回结构化JSON
        
        Args:
            pdf_path: PDF文件路径
            include_thoughts: 是否在结果中包含思考过程
            
        Returns:
            结构化的JSON数据
        """
        # 验证文件存在
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        # 检查文件大小
        self.check_file_size(pdf_path)
        
        # 调用API
        response = self.call_gemini_with_pdf(pdf_path)
        
        # 提取内容
        markdown_content, thought_content = self.extract_markdown_from_response(response)
        
        # 构建结构化JSON
        result = {
            "metadata": {
                "source_file": os.path.basename(pdf_path),
                "source_path": os.path.abspath(pdf_path),
                "file_size_bytes": os.path.getsize(pdf_path),
                "model": self.model_name,
                "parser": "GeminiPDFParser"
            },
            "ocr_result": {
                "markdown_content": markdown_content,
                "content_length": len(markdown_content)
            }
        }
        
        # 如果需要，添加思考过程
        if include_thoughts and thought_content:
            result["ocr_result"]["thought_process"] = thought_content
        
        # 添加原始API响应（可选）
        result["raw_response"] = response
        
        return result
    
    def save_result_to_file(self, result: Dict[str, Any], output_path: str, indent: int = 2):
        """
        将结果保存到JSON文件
        
        Args:
            result: 结构化JSON数据
            output_path: 输出文件路径
            indent: JSON缩进空格数
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=indent)
        
        print(f"结果已保存到: {output_path}")


def main():
    """
    主函数 - 支持命令行参数
    """
    import argparse
    
    # 解析命令行参数
    arg_parser = argparse.ArgumentParser(
        description="使用Gemini-3-flash-preview进行PDF OCR解析",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 解析单个PDF文件
  python pdf_ocr_parser.py input.pdf
  
  # 解析单个PDF文件并包含思考过程
  python pdf_ocr_parser.py input.pdf --include-thoughts
  
  # 解析多个PDF文件
  python pdf_ocr_parser.py file1.pdf file2.pdf file3.pdf
  
  # 指定输出目录
  python pdf_ocr_parser.py input.pdf --output-dir ./results
        """
    )
    
    arg_parser.add_argument(
        'pdf_files',
        nargs='*',
        help='要解析的PDF文件路径（支持多个文件）'
    )
    
    arg_parser.add_argument(
        '--output-dir',
        default='./output',
        help='输出目录路径（默认: ./output）'
    )
    
    arg_parser.add_argument(
        '--include-thoughts',
        action='store_true',
        help='在输出中包含模型思考过程'
    )
    
    args = arg_parser.parse_args()
    
    # 初始化解析器（自动从环境变量读取API密钥）
    try:
        parser = GeminiPDFParser()
        print(f"✓ 成功初始化Gemini PDF解析器")
        print(f"  模型: {parser.model_name}")
        print(f"  API密钥: {parser.api_key[:10]}...{parser.api_key[-5:]}")
        print()
        
    except ValueError as e:
        print(f"✗ 错误: {e}")
        return
    
    # 获取PDF文件列表
    pdf_files = args.pdf_files
    
    # 如果没有提供文件，交互式输入
    if not pdf_files:
        print("未提供PDF文件路径")
        pdf_file_path = input("请输入PDF文件路径（留空退出）: ").strip().strip('"').strip("'")
        
        if not pdf_file_path:
            print("未输入文件路径，退出程序")
            return
        
        pdf_files = [pdf_file_path]
    
    # 创建输出目录
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"✓ 输出目录: {output_dir.absolute()}\n")
    
    # 处理每个PDF文件
    total_files = len(pdf_files)
    success_count = 0
    
    for idx, pdf_file_path in enumerate(pdf_files, 1):
        # 去除可能的引号
        pdf_file_path = pdf_file_path.strip('"').strip("'")
        
        print("="*60)
        print(f"处理文件 [{idx}/{total_files}]: {Path(pdf_file_path).name}")
        print("="*60)
        
        try:
            # 解析PDF
            result = parser.parse_pdf_to_json(
                pdf_path=pdf_file_path,
                include_thoughts=args.include_thoughts
            )
            
            # 生成输出文件路径
            pdf_path = Path(pdf_file_path)
            output_path = output_dir / f"{pdf_path.stem}_ocr_result.json"
            
            # 保存结果
            parser.save_result_to_file(result, str(output_path))
            
            # 打印摘要
            print("\n✓ 解析成功!")
            print(f"  源文件: {result['metadata']['source_file']}")
            print(f"  文件大小: {result['metadata']['file_size_bytes']:,} bytes")
            print(f"  Markdown长度: {result['ocr_result']['content_length']:,} characters")
            print(f"  输出文件: {output_path.name}")
            
            # 打印Markdown内容预览
            print("\n📝 Markdown内容预览:")
            print("-"*60)
            content = result['ocr_result']['markdown_content']
            preview_length = min(500, len(content))
            print(content[:preview_length])
            if len(content) > preview_length:
                print("\n... (内容已截断，完整内容请查看输出JSON文件)")
            print("-"*60)
            
            success_count += 1
            
        except FileNotFoundError as e:
            print(f"\n✗ 文件错误: {e}")
        except Exception as e:
            print(f"\n✗ 解析失败: {e}")
            import traceback
            traceback.print_exc()
        
        print()
    
    # 打印总结
    print("="*60)
    print(f"处理完成: 成功 {success_count}/{total_files} 个文件")
    print(f"输出目录: {output_dir.absolute()}")
    print("="*60)


if __name__ == "__main__":
    main()
