# -*- coding: utf-8 -*-
"""
消息解析模块 - 使用智谱 GLM API
从文本和文件中提取会议/任务关键信息
"""

import os
import re
from pathlib import Path
from datetime import datetime
from typing import Optional

from zhipuai import ZhipuAI

# 配置文件路径
CONFIG_DIR = Path(__file__).parent.parent / "config"
SECRETS_FILE = CONFIG_DIR / "secrets.yaml"


class MessageParser:
    def __init__(self):
        self.client = None
        self.model = "glm-4-flash"  # 使用 flash 模型，速度快成本低
        self._init_client()

    def _init_client(self):
        """初始化 GLM 客户端"""
        api_key = self._load_api_key()
        if api_key:
            self.client = ZhipuAI(api_key=api_key)
        else:
            raise ValueError("未找到 GLM API Key，请检查 config/secrets.yaml")

    def _load_api_key(self) -> Optional[str]:
        """从配置文件加载 API Key"""
        import yaml

        if SECRETS_FILE.exists():
            with open(SECRETS_FILE, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                return config.get("glm", {}).get("api_key")
        return None

    def parse_text(self, text: str, leader: str = None) -> dict:
        """
        解析文本消息，提取关键信息

        Args:
            text: 原始消息文本
            leader: 标注的领导（可选）

        Returns:
            解析结果字典
        """
        prompt = f"""你是一个会议和任务信息提取助手。请从以下消息中提取关键信息。

消息内容：
{text}

请提取以下信息（如果存在），以 JSON 格式返回：
{{
    "type": "会议/报送/提醒/通知",
    "title": "标题或主题",
    "time": "时间（如：明天14:00、4月3日下午）",
    "deadline": "截止时间（如有）",
    "location": "地点",
    "participants": "参会人员或报送对象",
    "content": "关键内容摘要（50字以内）",
    "urgency": "紧急程度：高/中/低"
}}

注意：
1. 只返回 JSON，不要有其他内容
2. 如果某字段信息不存在，填 null
3. type 必须是：会议、报送、提醒、通知 之一
4. urgency 根据截止时间判断：今天内=高，本周内=中，其他=低
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
            )

            result_text = response.choices[0].message.content

            # 提取 JSON
            import json
            json_match = re.search(r'\{[^}]+\}', result_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = self._fallback_parse(text)

            # 添加领导标注
            if leader:
                result["leader"] = leader

            # 添加原始文本
            result["raw_text"] = text[:500]  # 限制长度
            result["parsed_at"] = datetime.now().isoformat()

            return result

        except Exception as e:
            print(f"解析失败: {e}")
            return self._fallback_parse(text)

    def _fallback_parse(self, text: str) -> dict:
        """简单的规则解析作为后备方案"""
        result = {
            "type": "通知",
            "title": None,
            "time": None,
            "deadline": None,
            "location": None,
            "participants": None,
            "content": text[:100] if text else None,
            "urgency": "低",
            "raw_text": text[:500] if text else None,
            "parsed_at": datetime.now().isoformat()
        }

        # 尝试提取时间
        time_patterns = [
            r'(\d{1,2}月\d{1,2}日[上下]午?\d{1,2}[:：]?\d{0,2})',
            r'(明天[上下]午?\s*\d{1,2}[:：]?\d{0,2})',
            r'(今天[上下]午?\s*\d{1,2}[:：]?\d{0,2})',
            r'(\d{1,2}[:：]\d{2})',
        ]
        for pattern in time_patterns:
            match = re.search(pattern, text)
            if match:
                result["time"] = match.group(1)
                break

        # 尝试提取地点
        location_match = re.search(r'地点[：:]\s*(.+?)(?:\n|$)', text)
        if location_match:
            result["location"] = location_match.group(1).strip()

        # 尝试提取截止时间
        deadline_match = re.search(r'截止[：:]?\s*(.+?)(?:\n|$|前)', text)
        if deadline_match:
            result["deadline"] = deadline_match.group(1).strip()
            result["type"] = "报送"
            result["urgency"] = "高"

        return result

    def parse_file(self, file_path: str, leader: str = None) -> dict:
        """
        解析文件内容

        Args:
            file_path: 文件路径
            leader: 标注的领导

        Returns:
            解析结果字典
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        # 提取文件文本内容
        text = self._extract_file_text(file_path, suffix)

        if text:
            result = self.parse_text(text, leader)
            result["file_name"] = path.name
            result["file_type"] = suffix
            return result

        return {
            "type": "通知",
            "title": path.name,
            "content": "无法解析文件内容",
            "file_name": path.name,
            "file_type": suffix,
            "parsed_at": datetime.now().isoformat()
        }

    def _extract_file_text(self, file_path: str, suffix: str) -> str:
        """从文件中提取文本"""
        try:
            if suffix == ".docx":
                return self._extract_docx(file_path)
            elif suffix == ".xlsx":
                return self._extract_xlsx(file_path)
            elif suffix == ".pptx":
                return self._extract_pptx(file_path)
            elif suffix == ".pdf":
                return self._extract_pdf(file_path)
            else:
                # 尝试直接读取文本
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read()[:3000]
        except Exception as e:
            print(f"文件解析失败: {e}")
            return ""

    def _extract_docx(self, file_path: str) -> str:
        """提取 Word 文档文本"""
        from docx import Document
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs if para.text])

    def _extract_xlsx(self, file_path: str) -> str:
        """提取 Excel 文本"""
        from openpyxl import load_workbook
        wb = load_workbook(file_path, data_only=True)
        texts = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(max_row=50):
                for cell in row:
                    if cell.value:
                        texts.append(str(cell.value))
        return "\n".join(texts)

    def _extract_pptx(self, file_path: str) -> str:
        """提取 PPT 文本"""
        from pptx import Presentation
        prs = Presentation(file_path)
        texts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    texts.append(shape.text)
        return "\n".join(texts)

    def _extract_pdf(self, file_path: str) -> str:
        """提取 PDF 文本"""
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        texts = []
        for page in reader.pages[:10]:  # 最多读取前10页
            texts.append(page.extract_text() or "")
        return "\n".join(texts)


if __name__ == "__main__":
    parser = MessageParser()

    # 测试解析
    test_text = """
    【关于召开党支部委员会专题（扩大）会议的通知】
    各部门、专班成员：
    根据安排，公司拟于明天下午召开党支部委员会专题(扩大)会议。现将有关事项通知如下：
    一、会议时间
    预计下午13:30
    二、会议地点
    西部智谷 B 区 6 栋 2 单元 602 会议室
    三、参会人员
    各部门中层及以上管理人员
    """

    result = parser.parse_text(test_text)
    print(result)
