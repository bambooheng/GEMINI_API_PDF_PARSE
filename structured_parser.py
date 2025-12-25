"""
结构化PDF解析器 - 将OCR结果转换为包含布局、语义和交易数据的结构化JSON

功能：
1. 提取文档元数据（银行、账号、时间周期等）
2. 分析PDF布局并提取边界框坐标
3. 解析HTML表格并提取交易记录
4. 计算账户摘要和验证指标
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal, InvalidOperation
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from dateutil import parser as date_parser


class MetadataExtractor:
    """从Markdown内容中提取文档元数据"""
    
    @staticmethod
    def extract(markdown_content: str, pdf_path: str) -> Dict[str, Any]:
        """
        提取文档元数据
        
        Args:
            markdown_content: OCR的Markdown内容
            pdf_path: PDF文件路径
            
        Returns:
            元数据字典
        """
        metadata = {
            "document_type": "BBVA_STATEMENT",
            "bank": "BBVA Mexico",
            "account_number": None,
            "client_number": None,
            "period": None,
            "total_pages": None,
            "extraction_date": datetime.now().isoformat()
        }
        
        # 提取账号
        account_match = re.search(r'No\.\s*de\s*Cuenta[:\s]+(\d+)', markdown_content, re.IGNORECASE)
        if account_match:
            metadata["account_number"] = account_match.group(1)
        
        # 提取客户号
        client_match = re.search(r'No\.\s*de\s*Cliente[:\s]+(\d+)', markdown_content, re.IGNORECASE)
        if client_match:
            metadata["client_number"] = client_match.group(1)
        
        # 提取总页数
        page_match = re.search(r'PAGINA\s+\d+\s*/\s*(\d+)', markdown_content, re.IGNORECASE)
        if page_match:
            metadata["total_pages"] = int(page_match.group(1))
        
        # 提取时间周期 (从表格或标题中)
        period_match = re.search(r'(JUN|JUL|AGO|SEP|OCT|NOV|DIC|ENE|FEB|MAR|ABR|MAY)[-\s]*(JUN|JUL|AGO|SEP|OCT|NOV|DIC|ENE|FEB|MAR|ABR|MAY)', markdown_content, re.IGNORECASE)
        if period_match:
            metadata["period"] = f"{period_match.group(1)}-{period_match.group(2)}"
        
        return metadata


class LayoutAnalyzer:
    """使用PyMuPDF分析PDF布局并提取边界框"""
    
    def __init__(self, pdf_path: str):
        """初始化布局分析器"""
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)
    
    def extract_page_layouts(self) -> List[Dict[str, Any]]:
        """
        提取所有页面的布局元素
        
        Returns:
            页面布局列表
        """
        pages = []
        
        for page_num in range(len(self.doc)):
            page = self.doc[page_num]
            page_dict = {
                "page_number": page_num + 1,
                "width": page.rect.width,
                "height": page.rect.height,
                "layout_elements": []
            }
            
            # 提取文本块
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if block["type"] == 0:  # 文本块
                    for line in block.get("lines", []):
                        text_content = ""
                        for span in line.get("spans", []):
                            text_content += span["text"]
                        
                        if text_content.strip():
                            element = {
                                "type": "text",
                                "content": text_content.strip(),
                                "bbox": [
                                    round(block["bbox"][0], 2),
                                    round(block["bbox"][1], 2),
                                    round(block["bbox"][2] - block["bbox"][0], 2),
                                    round(block["bbox"][3] - block["bbox"][1], 2)
                                ],
                                "confidence": 0.95,  # PyMuPDF的文本提取置信度很高
                                "semantic_type": self._classify_semantic_type(text_content)
                            }
                            page_dict["layout_elements"].append(element)
            
            # 提取表格
            tables = page.find_tables()
            for table in tables:
                bbox = table.bbox
                element = {
                    "type": "table",
                    "content": f"Table with {table.row_count} rows and {table.col_count} columns",
                    "bbox": [
                        round(bbox[0], 2),
                        round(bbox[1], 2),
                        round(bbox[2] - bbox[0], 2),
                        round(bbox[3] - bbox[1], 2)
                    ],
                    "confidence": 0.90,
                    "semantic_type": "data_table",
                    "table_data": self._extract_table_data(table)
                }
                page_dict["layout_elements"].append(element)
            
            # 提取图片
            images = page.get_images(full=True)
            for img_index, img in enumerate(images):
                try:
                    xref = img[0]
                    # 尝试获取图片边界框
                    try:
                        bbox = page.get_image_bbox(img)
                    except (ValueError, AttributeError):
                        # 如果get_image_bbox失败，跳过或使用默认值
                        continue
                    
                    element = {
                        "type": "image",
                        "content": f"Image {img_index + 1}",
                        "bbox": [
                            round(bbox.x0, 2) if hasattr(bbox, 'x0') else round(bbox[0], 2),
                            round(bbox.y0, 2) if hasattr(bbox, 'y0') else round(bbox[1], 2),
                            round((bbox.x1 - bbox.x0) if hasattr(bbox, 'x0') else (bbox[2] - bbox[0]), 2),
                            round((bbox.y1 - bbox.y0) if hasattr(bbox, 'y0') else (bbox[3] - bbox[1]), 2)
                        ],
                        "confidence": 1.0,
                        "semantic_type": "logo_or_graphic"
                    }
                    page_dict["layout_elements"].append(element)
                except Exception as e:
                    # 跳过有问题的图片，不中断整个流程
                    print(f"Warning: Failed to extract image {img_index}: {e}")
                    continue
            
            pages.append(page_dict)
        
        return pages
    
    def _classify_semantic_type(self, text: str) -> str:
        """分类文本的语义类型"""
        text_lower = text.lower()
        
        if re.search(r'(header|encabezado|bbva)', text_lower):
            return "header"
        elif re.search(r'(footer|pie|página)', text_lower):
            return "footer"
        elif re.search(r'(saldo|balance|inicial|final)', text_lower):
            return "balance"
        elif re.search(r'(fecha|descripcion|referencia|cargo|abono)', text_lower):
            return "transaction_header"
        elif re.search(r'(retiro|pago|spei|deposito)', text_lower):
            return "transaction"
        elif re.search(r'(cuenta|cliente|periodo)', text_lower):
            return "account_info"
        else:
            return "general_text"
    
    def _extract_table_data(self, table) -> Dict[str, Any]:
        """提取表格数据"""
        return {
            "rows": table.row_count,
            "columns": table.col_count,
            "cells": [[cell if cell else "" for cell in row] for row in table.extract()]
        }
    
    def close(self):
        """关闭PDF文档"""
        if self.doc:
            self.doc.close()


class TableParser:
    """解析HTML表格并提取结构化数据"""
    
    @staticmethod
    def parse_html_tables(markdown_content: str) -> List[Dict[str, Any]]:
        """
        从Markdown中提取所有HTML表格
        
        Args:
            markdown_content: 包含HTML表格的Markdown内容
            
        Returns:
            解析后的表格列表
        """
        soup = BeautifulSoup(markdown_content, 'lxml')
        tables = []
        
        for table_elem in soup.find_all('table'):
            table_data = {
                "headers": [],
                "rows": [],
                "table_type": None
            }
            
            # 提取表头
            headers = table_elem.find_all('th')
            if headers:
                table_data["headers"] = [h.get_text(strip=True) for h in headers]
            
            # 提取行
            for row in table_elem.find_all('tr'):
                cells = row.find_all(['td', 'th'])
                if cells:
                    row_data = [cell.get_text(strip=True) for cell in cells]
                    if row_data and any(row_data):  # 跳过空行
                        table_data["rows"].append(row_data)
            
            # 分类表格类型
            table_data["table_type"] = TableParser._classify_table_type(table_data)
            tables.append(table_data)
        
        return tables
    
    @staticmethod
    def _classify_table_type(table_data: Dict) -> str:
        """分类表格类型"""
        headers = table_data.get("headers", [])
        first_row = table_data.get("rows", [[]])[0] if table_data.get("rows") else []
        
        # 检查是否是交易表
        transaction_keywords = ["FECHA", "DESCRIPCION", "REFERENCIA", "CARGOS", "ABONOS", "SALDO"]
        if any(keyword in " ".join(headers).upper() for keyword in transaction_keywords):
            return "transactions"
        
        # 检查是否是账户摘要
        summary_keywords = ["SALDO INICIAL", "SALDO FINAL", "DEPOSITOS", "RETIROS"]
        if any(keyword in " ".join(str(row) for row in table_data.get("rows", [])).upper() for keyword in summary_keywords):
            return "account_summary"
        
        # 检查是否是账户信息
        if any("CUENTA" in str(cell).upper() or "CLIENTE" in str(cell).upper() for cell in first_row):
            return "account_info"
        
        return "general"


class TransactionExtractor:
    """从表格中提取交易记录"""
    
    @staticmethod
    def extract_transactions(tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        从表格中提取所有交易记录
        
        Args:
            tables: 解析后的表格列表
            
        Returns:
            交易记录列表
        """
        transactions = []
        
        for table in tables:
            if table["table_type"] == "transactions":
                transactions.extend(TransactionExtractor._parse_transaction_table(table))
        
        return transactions
    
    @staticmethod
    def _parse_transaction_table(table: Dict[str, Any]) -> List[Dict[str, Any]]:
        """解析单个交易表格"""
        transactions = []
        rows = table.get("rows", [])
        
        for row in rows:
            if len(row) < 4:  # 跳过不完整的行
                continue
            
            # 跳过表头行
            if any(keyword in " ".join(row).upper() for keyword in ["FECHA", "OPER", "LIQ", "DESCRIPCION"]):
                continue
            
            try:
                transaction = TransactionExtractor._parse_transaction_row(row)
                if transaction:
                    transactions.append(transaction)
            except Exception as e:
                # 记录解析错误但继续处理
                print(f"Warning: Failed to parse transaction row: {row[:2] if len(row) >= 2 else row} - {e}")
        
        return transactions
    
    @staticmethod
    def _parse_transaction_row(row: List[str]) -> Optional[Dict[str, Any]]:
        """解析单行交易数据"""
        # BBVA交易表格式: [FECHA_OPER, FECHA_LIQ, DESCRIPCION, REFERENCIA, CARGOS, ABONOS, SALDO_OPER, SALDO_LIQ]
        if len(row) < 6:
            return None
        
        # 提取日期
        date_oper = row[0].strip() if len(row) > 0 else ""
        date_liq = row[1].strip() if len(row) > 1 else ""
        
        # 如果两个日期都为空，跳过
        if not date_oper and not date_liq:
            return None
        
        transaction = {
            "date_operation": TransactionExtractor._parse_date(date_oper),
            "date_liquidation": TransactionExtractor._parse_date(date_liq),
            "description": row[2].strip() if len(row) > 2 else "",
            "reference": row[3].strip() if len(row) > 3 else "",
            "amount_debit": TransactionExtractor._parse_amount(row[4] if len(row) > 4 else ""),
            "amount_credit": TransactionExtractor._parse_amount(row[5] if len(row) > 5 else ""),
            "balance_operation": TransactionExtractor._parse_amount(row[6] if len(row) > 6 else ""),
            "balance_liquidation": TransactionExtractor._parse_amount(row[7] if len(row) > 7 else ""),
            "raw_text": " | ".join(row),
            "bbox": None  # 将在后续与布局分析结果合并时填充
        }
        
        return transaction
    
    @staticmethod
    def _parse_date(date_str: str) -> Optional[str]:
        """解析日期字符串"""
        if not date_str or date_str.strip() == "":
            return None
        
        try:
            # BBVA格式: "DD/MMM" 如 "21/JUN"
            month_map = {
                "ENE": "01", "FEB": "02", "MAR": "03", "ABR": "04",
                "MAY": "05", "JUN": "06", "JUL": "07", "AGO": "08",
                "SEP": "09", "OCT": "10", "NOV": "11", "DIC": "12"
            }
            
            match = re.match(r'(\d{1,2})/(\w+)', date_str.upper())
            if match:
                day = match.group(1).zfill(2)
                month_abbr = match.group(2)[:3]
                month = month_map.get(month_abbr, "01")
                # 假设年份为2025 (可以根据实际情况调整)
                return f"2025-{month}-{day}"
            
            return date_str
        except Exception:
            return date_str
    
    @staticmethod
    def _parse_amount(amount_str: str) -> Optional[float]:
        """解析金额字符串"""
        if not amount_str or amount_str.strip() == "":
            return None
        
        try:
            # 移除逗号和货币符号
            cleaned = re.sub(r'[,$\s]', '', amount_str)
            return float(cleaned)
        except (ValueError, InvalidOperation):
            return None
    
    @staticmethod
    def extract_account_summary(tables: List[Dict[str, Any]], transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """提取账户摘要信息"""
        summary = {
            "initial_balance": None,
            "final_balance": None,
            "total_deposits": None,
            "total_withdrawals": None,
            "total_transactions": len(transactions),
            "transaction_count_debit": 0,
            "transaction_count_credit": 0
        }
        
        # 从表格中提取摘要数据
        for table in tables:
            if table["table_type"] == "account_summary":
                for row in table.get("rows", []):
                    row_text = " ".join(row).upper()
                    
                    if "SALDO INICIAL" in row_text:
                        summary["initial_balance"] = TransactionExtractor._parse_amount(row[-1])
                    elif "SALDO FINAL" in row_text:
                        summary["final_balance"] = TransactionExtractor._parse_amount(row[-1])
                    elif "DEPOSITOS" in row_text or "ABONOS" in row_text:
                        summary["total_deposits"] = TransactionExtractor._parse_amount(row[-1])
                    elif "RETIROS" in row_text or "CARGOS" in row_text:
                        summary["total_withdrawals"] = TransactionExtractor._parse_amount(row[-1])
        
        # 从交易记录中统计
        for txn in transactions:
            if txn.get("amount_debit"):
                summary["transaction_count_debit"] += 1
            if txn.get("amount_credit"):
                summary["transaction_count_credit"] += 1
        
        return summary


class StructuredParser:
    """主解析器 - 整合所有组件生成结构化JSON"""
    
    def __init__(self, pdf_path: str):
        """初始化解析器"""
        self.pdf_path = pdf_path
        self.layout_analyzer = LayoutAnalyzer(pdf_path)
    
    def parse(self, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        完整解析流程
        
        Args:
            ocr_result: Gemini OCR的原始结果
            
        Returns:
            结构化JSON
        """
        markdown_content = ocr_result.get("ocr_result", {}).get("markdown_content", "")
        
        # 1. 提取元数据
        metadata = MetadataExtractor.extract(markdown_content, self.pdf_path)
        
        # 2. 分析布局
        pages = self.layout_analyzer.extract_page_layouts()
        
        # 3. 解析表格
        tables = TableParser.parse_html_tables(markdown_content)
        
        # 4. 提取交易记录
        transactions = TransactionExtractor.extract_transactions(tables)
        
        # 5. 提取账户摘要
        account_summary = TransactionExtractor.extract_account_summary(tables, transactions)
        account_summary["transactions"] = transactions
        
        # 6. 计算验证指标
        validation_metrics = self._calculate_validation_metrics(
            ocr_result, metadata, pages, transactions
        )
        
        # 7. 构建最终结构
        structured_output = {
            "metadata": metadata,
            "pages": pages,
            "structured_data": {
                "account_summary": account_summary
            },
            "validation_metrics": validation_metrics
        }
        
        return structured_output
    
    def _calculate_validation_metrics(
        self,
        ocr_result: Dict[str, Any],
        metadata: Dict[str, Any],
        pages: List[Dict[str, Any]],
        transactions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """计算验证指标"""
        total_elements = sum(len(page.get("layout_elements", [])) for page in pages)
        extracted_transactions = len(transactions)
        
        # 估算提取完整性
        expected_fields = ["account_number", "client_number", "period", "total_pages"]
        filled_fields = sum(1 for field in expected_fields if metadata.get(field))
        metadata_completeness = (filled_fields / len(expected_fields)) * 100
        
        # 交易数据完整性
        complete_transactions = sum(
            1 for txn in transactions
            if txn.get("date_operation") and txn.get("description") and
            (txn.get("amount_debit") is not None or txn.get("amount_credit") is not None)
        )
        transaction_completeness = (
            (complete_transactions / extracted_transactions * 100)
            if extracted_transactions > 0 else 0
        )
        
        return {
            "extraction_completeness": round((metadata_completeness + transaction_completeness) / 2, 2),
            "metadata_completeness": round(metadata_completeness, 2),
            "transaction_completeness": round(transaction_completeness, 2),
            "total_layout_elements": total_elements,
            "total_transactions_extracted": extracted_transactions,
            "complete_transactions": complete_transactions,
            "position_accuracy": "N/A",  # 需要人工验证
            "content_accuracy": "N/A",
            "discrepancy_report": []
        }
    
    def close(self):
        """清理资源"""
        self.layout_analyzer.close()


def parse_pdf_structured(pdf_path: str, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：解析PDF为结构化JSON
    
    Args:
        pdf_path: PDF文件路径
        ocr_result: Gemini OCR结果
        
    Returns:
        结构化JSON
    """
    parser = StructuredParser(pdf_path)
    try:
        return parser.parse(ocr_result)
    finally:
        parser.close()
