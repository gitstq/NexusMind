"""本地存储引擎模块测试"""

import json
import os
import shutil
import tempfile
import unittest

from nexusmind.core.storage import Storage


class TestStorage(unittest.TestCase):
    """Storage类的测试用例。"""

    def setUp(self):
        """测试前准备：创建临时目录和存储引擎。"""
        self.test_dir = tempfile.mkdtemp()
        self.storage = Storage(data_dir=self.test_dir, backup_count=3, auto_backup=True)

    def tearDown(self):
        """测试后清理：删除临时目录。"""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_create_and_read(self):
        """测试创建和读取记录。"""
        record_id = self.storage.create("test_col", {"name": "test", "value": 42})
        self.assertIsNotNone(record_id)

        record = self.storage.read("test_col", record_id)
        self.assertIsNotNone(record)
        self.assertEqual(record["name"], "test")
        self.assertEqual(record["value"], 42)
        self.assertIn("_id", record)
        self.assertIn("_created_at", record)

    def test_create_with_custom_id(self):
        """测试使用自定义ID创建记录。"""
        record_id = self.storage.create(
            "test_col", {"name": "custom"}, record_id="my_custom_id"
        )
        self.assertEqual(record_id, "my_custom_id")

        record = self.storage.read("test_col", "my_custom_id")
        self.assertEqual(record["name"], "custom")

    def test_update(self):
        """测试更新记录。"""
        record_id = self.storage.create("test_col", {"name": "original", "count": 1})
        result = self.storage.update("test_col", record_id, {"name": "updated", "count": 5})

        self.assertTrue(result)
        record = self.storage.read("test_col", record_id)
        self.assertEqual(record["name"], "updated")
        self.assertEqual(record["count"], 5)

    def test_update_nonexistent(self):
        """测试更新不存在的记录。"""
        result = self.storage.update("test_col", "nonexistent_id", {"name": "test"})
        self.assertFalse(result)

    def test_update_protected_fields(self):
        """测试更新时保护内部字段。"""
        record_id = self.storage.create("test_col", {"name": "test"})
        original_created = self.storage.read("test_col", record_id)["_created_at"]

        self.storage.update("test_col", record_id, {"_created_at": "modified"})
        record = self.storage.read("test_col", record_id)
        self.assertEqual(record["_created_at"], original_created)

    def test_delete(self):
        """测试删除记录。"""
        record_id = self.storage.create("test_col", {"name": "to_delete"})
        result = self.storage.delete("test_col", record_id)

        self.assertTrue(result)
        self.assertIsNone(self.storage.read("test_col", record_id))

    def test_delete_nonexistent(self):
        """测试删除不存在的记录。"""
        result = self.storage.delete("test_col", "nonexistent_id")
        self.assertFalse(result)

    def test_list_all(self):
        """测试列出所有记录。"""
        for i in range(5):
            self.storage.create("test_col", {"index": i})

        records = self.storage.list_all("test_col")
        self.assertEqual(len(records), 5)

    def test_list_all_with_limit(self):
        """测试列出记录时限制数量。"""
        for i in range(10):
            self.storage.create("test_col", {"index": i})

        records = self.storage.list_all("test_col", limit=3)
        self.assertEqual(len(records), 3)

    def test_find(self):
        """测试条件查询。"""
        self.storage.create("test_col", {"type": "a", "value": 1})
        self.storage.create("test_col", {"type": "b", "value": 2})
        self.storage.create("test_col", {"type": "a", "value": 3})

        results = self.storage.find("test_col", {"type": "a"})
        self.assertEqual(len(results), 2)

    def test_find_no_match(self):
        """测试条件查询无匹配。"""
        self.storage.create("test_col", {"type": "a"})
        results = self.storage.find("test_col", {"type": "z"})
        self.assertEqual(len(results), 0)

    def test_count(self):
        """测试记录计数。"""
        self.assertEqual(self.storage.count("test_col"), 0)

        for i in range(3):
            self.storage.create("test_col", {"i": i})

        self.assertEqual(self.storage.count("test_col"), 3)

    def test_exists(self):
        """测试记录存在性检查。"""
        record_id = self.storage.create("test_col", {"name": "exists"})
        self.assertTrue(self.storage.exists("test_col", record_id))
        self.assertFalse(self.storage.exists("test_col", "nonexistent"))

    def test_clear(self):
        """测试清空集合。"""
        for i in range(5):
            self.storage.create("test_col", {"i": i})

        result = self.storage.clear("test_col")
        self.assertTrue(result)
        self.assertEqual(self.storage.count("test_col"), 0)

    def test_list_collections(self):
        """测试列出所有集合。"""
        self.storage.create("col1", {"name": "a"})
        self.storage.create("col2", {"name": "b"})

        collections = self.storage.list_collections()
        self.assertIn("col1", collections)
        self.assertIn("col2", collections)

    def test_export_and_import(self):
        """测试导出和导入集合。"""
        for i in range(3):
            self.storage.create("test_col", {"index": i, "data": f"item_{i}"})

        export_path = os.path.join(self.test_dir, "export.json")
        result = self.storage.export_collection("test_col", export_path)
        self.assertTrue(result)
        self.assertTrue(os.path.exists(export_path))

        new_storage = Storage(data_dir=os.path.join(self.test_dir, "new"))
        import_result = new_storage.import_collection("imported", export_path)
        self.assertTrue(import_result)
        self.assertEqual(new_storage.count("imported"), 3)

    def test_backup_created(self):
        """测试自动备份机制。"""
        record_id = self.storage.create("backup_test", {"name": "first"})
        self.storage.update("backup_test", record_id, {"name": "second"})

        backup_dir = os.path.join(self.test_dir, "backups")
        backup_files = [f for f in os.listdir(backup_dir) if f.endswith(".bak")]
        self.assertTrue(len(backup_files) > 0, "应该创建备份文件")

    def test_flush(self):
        """测试刷新缓存到磁盘。"""
        self.storage.create("flush_test", {"name": "test"})
        self.storage.flush()

        filepath = os.path.join(self.test_dir, "flush_test.json")
        self.assertTrue(os.path.exists(filepath))
        with open(filepath, "r") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)


if __name__ == "__main__":
    unittest.main()
