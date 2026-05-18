"""文档处理模块测试"""

import os
import shutil
import tempfile
import unittest

from nexusmind.core.config import Config
from nexusmind.modules.doc import DocModule


class TestDocModule(unittest.TestCase):
    """DocModule类的测试用例。"""

    def setUp(self):
        """测试前准备。"""
        self.test_dir = tempfile.mkdtemp()
        self.config = Config(config_dir=os.path.join(self.test_dir, "config"))
        self.doc = DocModule(self.config)

    def tearDown(self):
        """测试后清理。"""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_parse_markdown_headings(self):
        """测试解析Markdown标题。"""
        text = "# 一级标题\n## 二级标题\n### 三级标题"
        result = self.doc.parse_markdown(text)

        self.assertEqual(len(result["headings"]), 3)
        self.assertEqual(result["headings"][0]["level"], 1)
        self.assertEqual(result["headings"][0]["title"], "一级标题")

    def test_parse_markdown_links(self):
        """测试解析Markdown链接。"""
        text = "这是一个[链接](https://example.com)和另一个[文档](doc.md)"
        result = self.doc.parse_markdown(text)

        self.assertEqual(len(result["links"]), 2)
        self.assertEqual(result["links"][0]["text"], "链接")
        self.assertEqual(result["links"][0]["url"], "https://example.com")

    def test_parse_markdown_images(self):
        """测试解析Markdown图片。"""
        text = "![图片](image.png)"
        result = self.doc.parse_markdown(text)

        self.assertEqual(len(result["images"]), 1)
        self.assertEqual(result["images"][0]["alt"], "图片")

    def test_extract_metadata(self):
        """测试提取文档元数据。"""
        text = """---
title: 测试文档
author: NexusMind
---

# 正文内容
"""
        metadata = self.doc.extract_metadata(text)
        self.assertEqual(metadata["title"], "测试文档")
        self.assertEqual(metadata["author"], "NexusMind")

    def test_extract_metadata_none(self):
        """测试无元数据时返回空字典。"""
        text = "# 没有元数据的文档"
        metadata = self.doc.extract_metadata(text)
        self.assertEqual(len(metadata), 0)

    def test_extract_summary(self):
        """测试提取文本摘要。"""
        text = (
            "NexusMind是一个轻量级终端个人AI智能工作台。"
            "它整合了AI对话、代码分析、文档处理和知识管理四大核心模块。"
            "纯Python实现，零外部依赖。"
            "支持Windows、macOS和Linux跨平台运行。"
            "模块化架构设计，易于扩展。"
            "提供了丰富的命令行接口和交互式仪表板。"
            "用户可以通过简单的命令完成各种操作。"
        )
        summary = self.doc.extract_summary(text, max_sentences=3)
        self.assertTrue(len(summary) > 0)
        self.assertTrue(len(summary) <= len(text))

    def test_extract_summary_short_text(self):
        """测试短文本摘要直接返回原文。"""
        text = "短文本。"
        summary = self.doc.extract_summary(text)
        self.assertEqual(summary.strip(), text.strip())

    def test_extract_keywords(self):
        """测试提取关键词。"""
        text = """
        Python是一种广泛使用的高级编程语言。Python的设计哲学强调代码的可读性和简洁性。
        Python支持多种编程范式，包括面向对象编程、函数式编程和过程式编程。
        Python拥有丰富的标准库和第三方包生态系统。
        """
        keywords = self.doc.extract_keywords(text, count=5)
        self.assertTrue(len(keywords) > 0)
        self.assertTrue(len(keywords) <= 5)

        words = [w for w, _ in keywords]
        word_list_lower = [w.lower() for w in words]
        self.assertTrue(any("python" in w for w in word_list_lower))

    def test_extract_keywords_empty(self):
        """测试空文本关键词提取。"""
        keywords = self.doc.extract_keywords("")
        self.assertEqual(len(keywords), 0)

    def test_text_statistics(self):
        """测试文本统计。"""
        text = "Hello world. This is a test.\n\nSecond paragraph here."
        stats = self.doc.text_statistics(text)

        self.assertGreater(stats["characters"], 0)
        self.assertGreater(stats["words"], 0)
        self.assertEqual(stats["paragraphs"], 2)
        self.assertGreater(stats["reading_time_minutes"], 0)

    def test_text_statistics_chinese(self):
        """测试中文文本统计。"""
        text = "这是一段中文测试文本。它包含了一些中文字符。"
        stats = self.doc.text_statistics(text)

        self.assertGreater(stats["chinese_chars"], 0)
        self.assertGreater(stats["reading_time_minutes"], 0)

    def test_validate_markdown_valid(self):
        """测试验证有效的Markdown。"""
        text = "# 标题\n\n正文内容。\n"
        result = self.doc.validate_markdown(text)

        self.assertTrue(result["is_valid"])

    def test_validate_markdown_heading_space(self):
        """测试检测标题后缺少空格。"""
        text = "#标题缺少空格\n"
        result = self.doc.validate_markdown(text)

        self.assertTrue(any("空格" in issue["message"] for issue in result["issues"]))

    def test_validate_markdown_missing_newline(self):
        """测试检测文件末尾缺少换行。"""
        text = "# 标题\n\n内容"
        result = self.doc.validate_markdown(text)

        self.assertTrue(any("换行" in issue["message"] for issue in result["issues"]))

    def test_process_file(self):
        """测试处理文件。"""
        filepath = os.path.join(self.test_dir, "test.md")
        with open(filepath, "w") as f:
            f.write("# 测试文档\n\n这是一段测试内容。用于验证文档处理功能。\n")

        result = self.doc.process_file(filepath)
        self.assertIn("statistics", result)
        self.assertIn("keywords", result)
        self.assertIn("summary", result)
        self.assertIn("validation", result)

    def test_process_file_nonexistent(self):
        """测试处理不存在的文件。"""
        result = self.doc.process_file("/nonexistent/file.md")
        self.assertIn("error", result)

    def test_format_report(self):
        """测试格式化报告。"""
        result = {
            "filename": "test.md",
            "statistics": {
                "characters": 100,
                "words": 20,
                "chinese_chars": 50,
                "sentences": 3,
                "paragraphs": 2,
                "lines": 5,
                "reading_time_minutes": 1,
            },
            "keywords": [("test", 0.5), ("doc", 0.3)],
            "summary": "测试摘要",
            "validation": {"issues": [], "issue_count": 0},
        }

        report = self.doc.format_report(result)
        self.assertIn("文档分析报告", report)
        self.assertIn("test.md", report)

    def test_format_report_error(self):
        """测试格式化错误报告。"""
        result = {"error": "无法读取文件"}
        report = self.doc.format_report(result)
        self.assertIn("错误", report)


if __name__ == "__main__":
    unittest.main()
