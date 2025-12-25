# PDF OCR 解析工具

使用 Gemini-3-flash-preview 模型进行 PDF 文档的 OCR 解析，将 PDF 转换为 Markdown 格式，并输出结构化 JSON。

## 功能特点

1. **API 调用**: 使用 REST API 方式调用 Gemini-3-flash-preview 模型
2. **OCR 解析**: 将 PDF 文档转换为高质量的 Markdown 格式
3. **结构化输出**: 输出完整的 JSON 格式结果，包含元数据和 OCR 内容
4. **保留原文**: 保留文档原始语言，不进行任何翻译
5. **环境变量支持**: 从系统环境变量读取 API 密钥

## 系统要求

- Python 3.7+
- 有效的 Gemini API 密钥

## 安装

1. 克隆或下载本项目

2. 安装依赖：
```bash
pip install -r requirements.txt
```

3. 设置环境变量 `GEMINI_API_KEY`：

**Windows (PowerShell)**:
```powershell
$env:GEMINI_API_KEY = "your_api_key_here"
```

**Windows (CMD)**:
```cmd
set GEMINI_API_KEY=your_api_key_here
```

**永久设置 (Windows)**:
```powershell
[System.Environment]::SetEnvironmentVariable('GEMINI_API_KEY', 'your_api_key_here', 'User')
```

**Linux/Mac**:
```bash
export GEMINI_API_KEY="your_api_key_here"
```

## 使用方法

### 方法 1: 交互式运行

直接运行脚本，然后输入 PDF 文件路径：

```bash
python pdf_ocr_parser.py
```

### 方法 2: 在代码中使用

```python
from pdf_ocr_parser import GeminiPDFParser

# 初始化解析器
parser = GeminiPDFParser()

# 解析 PDF
result = parser.parse_pdf_to_json(
    pdf_path="path/to/your/document.pdf",
    include_thoughts=False  # 设置为 True 可包含模型思考过程
)

# 保存结果
parser.save_result_to_file(result, "output.json")

# 访问解析结果
markdown_content = result['ocr_result']['markdown_content']
print(markdown_content)
```

## 输出格式

输出的 JSON 文件包含以下结构：

```json
{
  "metadata": {
    "source_file": "文档名称.pdf",
    "source_path": "文档完整路径",
    "file_size_bytes": 12345,
    "model": "gemini-3-flash-preview",
    "parser": "GeminiPDFParser"
  },
  "ocr_result": {
    "markdown_content": "转换后的 Markdown 内容",
    "content_length": 5000
  },
  "raw_response": {
    // Gemini API 的原始响应
  }
}
```

## OCR 解析规则

本工具使用以下提示词进行 OCR 解析：

- ✅ 包含页面上的所有信息（包括页眉、页脚、子文本）
- ✅ 表格以 HTML 格式返回
- ✅ 图表和信息图表解释为 Markdown 格式，优先使用表格格式
- ✅ 复选框使用 ☐ 和 ☑ 表示
- ✅ 仅返回 Markdown 内容，不包含解释文字
- ✅ 保留原文档语言

## 示例

```python
from pdf_ocr_parser import GeminiPDFParser

# 创建解析器实例
parser = GeminiPDFParser()

# 解析银行对账单
result = parser.parse_pdf_to_json("bank_statement.pdf")

# 查看 Markdown 内容
print(result['ocr_result']['markdown_content'])

# 保存为 JSON 文件
parser.save_result_to_file(result, "bank_statement_ocr.json")
```

## 注意事项

1. **API 密钥安全**: 不要在代码中硬编码 API 密钥，始终使用环境变量
2. **文件大小限制**: Gemini API 对文件大小有限制，超大 PDF 可能需要分页处理
3. **网络超时**: 大文件处理时间较长，已设置 300 秒超时
4. **原文保留**: 系统不会翻译内容，保持原文档语言

## 故障排除

### 错误: "未找到API密钥"
确保已正确设置环境变量 `GEMINI_API_KEY`

### 错误: "API调用失败: 400"
检查 API 密钥是否有效，PDF 文件是否损坏

### 错误: "请求超时"
尝试处理较小的 PDF 文件，或增加超时时间

## 技术架构

- **PDF 编码**: 使用 base64 编码将 PDF 转换为可传输格式
- **API 调用**: 使用 requests 库进行 HTTP POST 请求
- **响应解析**: 提取 Gemini API 返回的 text 和 thought 部分
- **JSON 输出**: 使用 Python 标准库 json 模块生成格式化输出

## 许可证

MIT License
