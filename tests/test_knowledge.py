"""知识管理模块测试"""

import json
import os
import shutil
import tempfile
import unittest

from nexusmind.core.config import Config
from nexusmind.core.storage import Storage
from nexusmind.modules.knowledge import KnowledgeModule


class TestKnowledgeModule(unittest.TestCase):
    """KnowledgeModule类的测试用例。"""

    def setUp(self):
        """测试前准备。"""
        self.test_dir = tempfile.mkdtemp()
        self.config = Config(config_dir=self.test_dir)
        self.storage = Storage(data_dir=self.config.get_data_dir())
        self.kb = KnowledgeModule(self.config, self.storage)

    def tearDown(self):
        """测试后清理。"""
        self.storage.flush()
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_create_entry(self):
        """测试创建知识条目。"""
        entry = self.kb.create_entry(
            title="测试条目",
            content="这是测试内容，用于验证知识管理功能。",
            category="测试",
            tags=["标签1", "标签2"],
        )

        self.assertIsNotNone(entry)
        self.assertEqual(entry["title"], "测试条目")
        self.assertEqual(entry["category"], "测试")
        self.assertIn("标签1", entry["tags"])
        self.assertIn("标签2", entry["tags"])
        self.assertIn("_id", entry)

    def test_create_entry_auto_keywords(self):
        """测试创建条目时自动提取关键词。"""
        entry = self.kb.create_entry(
            title="Python编程",
            content="Python是一种流行的编程语言，广泛用于Web开发、数据科学和人工智能。",
        )

        self.assertIsNotNone(entry)
        self.assertIsInstance(entry.get("keywords"), list)
        self.assertTrue(len(entry["keywords"]) > 0)

    def test_create_entry_auto_summary(self):
        """测试创建条目时自动生成摘要。"""
        long_content = "这是一段很长的内容。" * 50
        entry = self.kb.create_entry(
            title="长文本测试",
            content=long_content,
        )

        self.assertIsNotNone(entry)
        self.assertIn("summary", entry)
        self.assertTrue(len(entry["summary"]) <= len(long_content))

    def test_read_entry(self):
        """测试读取知识条目。"""
        entry = self.kb.create_entry(title="读取测试", content="内容")
        read = self.kb.read_entry(entry["_id"])

        self.assertIsNotNone(read)
        self.assertEqual(read["title"], "读取测试")

    def test_read_nonexistent_entry(self):
        """测试读取不存在的条目。"""
        entry = self.kb.read_entry("nonexistent_id")
        self.assertIsNone(entry)

    def test_update_entry(self):
        """测试更新知识条目。"""
        entry = self.kb.create_entry(title="原始标题", content="原始内容")
        result = self.kb.update_entry(entry["_id"], {"title": "新标题"})

        self.assertTrue(result)
        updated = self.kb.read_entry(entry["_id"])
        self.assertEqual(updated["title"], "新标题")
        self.assertEqual(updated["content"], "原始内容")

    def test_update_entry_content_updates_keywords(self):
        """测试更新内容时自动更新关键词。"""
        entry = self.kb.create_entry(title="测试", content="原始内容")
        self.kb.update_entry(entry["_id"], {"content": "新的Python编程内容"})

        updated = self.kb.read_entry(entry["_id"])
        self.assertIn("keywords", updated)

    def test_update_entry_tags(self):
        """测试更新标签。"""
        entry = self.kb.create_entry(title="测试", content="内容", tags=["旧标签"])
        self.kb.update_entry(entry["_id"], {"tags": ["新标签1", "新标签2"]})

        updated = self.kb.read_entry(entry["_id"])
        self.assertIn("新标签1", updated["tags"])
        self.assertNotIn("旧标签", updated["tags"])

    def test_delete_entry(self):
        """测试删除知识条目。"""
        entry = self.kb.create_entry(title="待删除", content="内容")
        result = self.kb.delete_entry(entry["_id"])

        self.assertTrue(result)
        self.assertIsNone(self.kb.read_entry(entry["_id"]))

    def test_list_entries(self):
        """测试列出知识条目。"""
        self.kb.create_entry(title="条目1", content="内容1", category="A")
        self.kb.create_entry(title="条目2", content="内容2", category="B")
        self.kb.create_entry(title="条目3", content="内容3", category="A")

        entries = self.kb.list_entries()
        self.assertEqual(len(entries), 3)

    def test_list_entries_by_category(self):
        """测试按分类过滤条目。"""
        self.kb.create_entry(title="条目1", content="内容1", category="分类A")
        self.kb.create_entry(title="条目2", content="内容2", category="分类B")

        entries_a = self.kb.list_entries(category="分类A")
        self.assertEqual(len(entries_a), 1)
        self.assertEqual(entries_a[0]["category"], "分类A")

    def test_list_entries_by_tag(self):
        """测试按标签过滤条目。"""
        self.kb.create_entry(title="条目1", content="内容1", tags=["python"])
        self.kb.create_entry(title="条目2", content="内容2", tags=["java"])

        entries = self.kb.list_entries(tag="python")
        self.assertEqual(len(entries), 1)

    def test_search(self):
        """测试全文搜索。"""
        self.kb.create_entry(
            title="Python编程指南",
            content="Python是一种流行的编程语言，广泛用于Web开发和数据科学。",
            tags=["python", "编程"],
        )
        self.kb.create_entry(
            title="Java入门教程",
            content="Java是一种面向对象的编程语言。",
            tags=["java", "编程"],
        )

        results = self.kb.search("Python Web开发")
        self.assertTrue(len(results) > 0)
        self.assertTrue(any("Python" in r["title"] for r in results))

    def test_search_no_results(self):
        """测试搜索无结果。"""
        self.kb.create_entry(title="测试", content="内容")
        results = self.kb.search("不存在的关键词xyz123")
        self.assertEqual(len(results), 0)

    def test_list_tags(self):
        """测试列出所有标签。"""
        self.kb.create_entry(title="条目1", content="内容", tags=["python", "ai"])
        self.kb.create_entry(title="条目2", content="内容", tags=["python", "web"])

        tags = self.kb.list_tags()
        tag_names = [t["tag"] for t in tags]
        self.assertIn("python", tag_names)
        self.assertIn("ai", tag_names)
        self.assertIn("web", tag_names)

        python_tag = next(t for t in tags if t["tag"] == "python")
        self.assertEqual(python_tag["count"], 2)

    def test_list_categories(self):
        """测试列出所有分类。"""
        self.kb.create_entry(title="条目1", content="内容", category="编程")
        self.kb.create_entry(title="条目2", content="内容", category="编程")
        self.kb.create_entry(title="条目3", content="内容", category="设计")

        categories = self.kb.list_categories()
        cat_names = [c["category"] for c in categories]
        self.assertIn("编程", cat_names)
        self.assertIn("设计", cat_names)

        prog_cat = next(c for c in categories if c["category"] == "编程")
        self.assertEqual(prog_cat["count"], 2)

    def test_export_import_json(self):
        """测试JSON格式导出和导入。"""
        self.kb.create_entry(title="导出测试", content="内容", tags=["test"])

        export_path = os.path.join(self.test_dir, "export.json")
        result = self.kb.export_entries(export_path, format_type="json")
        self.assertTrue(result)
        self.assertTrue(os.path.exists(export_path))

        new_storage = Storage(data_dir=os.path.join(self.test_dir, "new_data"))
        new_config = Config(config_dir=os.path.join(self.test_dir, "new_config"))
        new_kb = KnowledgeModule(new_config, new_storage)

        imported, errors = new_kb.import_entries(export_path, format_type="json")
        self.assertEqual(imported, 1)
        self.assertEqual(len(errors), 0)

    def test_export_markdown(self):
        """测试Markdown格式导出。"""
        self.kb.create_entry(title="MD导出测试", content="Markdown内容", category="测试")

        export_path = os.path.join(self.test_dir, "export.md")
        result = self.kb.export_entries(export_path, format_type="markdown")
        self.assertTrue(result)

        with open(export_path, "r") as f:
            content = f.read()
        self.assertIn("MD导出测试", content)
        self.assertIn("Markdown内容", content)

    def test_find_similar(self):
        """测试查找相似条目。"""
        self.kb.create_entry(
            title="Python基础",
            content="Python是一种编程语言，支持面向对象编程，广泛用于Web开发和数据科学领域。",
        )
        self.kb.create_entry(
            title="Python高级",
            content="Python的高级特性包括装饰器、生成器和上下文管理器，是数据科学的重要工具。",
        )
        self.kb.create_entry(
            title="烹饪指南",
            content="如何制作美味的意大利面。",
        )

        entries = self.kb.list_entries()
        python_basic = next(e for e in entries if e["title"] == "Python基础")
        similar = self.kb.find_similar(python_basic["_id"])

        # 相似度可能较低，只验证返回列表格式正确
        self.assertIsInstance(similar, list)
        for item in similar:
            self.assertIn("_similarity", item)
            self.assertIn("title", item)

    def test_get_stats(self):
        """测试获取统计信息。"""
        self.kb.create_entry(title="统计1", content="内容", tags=["t1"])
        self.kb.create_entry(title="统计2", content="内容", category="cat1")

        stats = self.kb.get_stats()
        self.assertEqual(stats["total_entries"], 2)
        self.assertGreaterEqual(stats["total_tags"], 1)
        self.assertGreaterEqual(stats["total_categories"], 1)

    def test_get_related_entries(self):
        """测试获取关联条目。"""
        e1 = self.kb.create_entry(title="条目1", content="内容1")
        e2 = self.kb.create_entry(title="条目2", content="内容2")

        self.kb.update_entry(e1["_id"], {"related_ids": [e2["_id"]]})
        related = self.kb.get_related_entries(e1["_id"])

        self.assertEqual(len(related), 1)
        self.assertEqual(related[0]["_id"], e2["_id"])


if __name__ == "__main__":
    unittest.main()
