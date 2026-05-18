"""AI对话模块测试"""

import os
import shutil
import tempfile
import unittest

from nexusmind.core.config import Config
from nexusmind.core.storage import Storage
from nexusmind.modules.chat import ChatModule


class TestChatModule(unittest.TestCase):
    """ChatModule类的测试用例。"""

    def setUp(self):
        """测试前准备。"""
        self.test_dir = tempfile.mkdtemp()
        self.config = Config(config_dir=self.test_dir)
        self.storage = Storage(data_dir=self.config.get_data_dir())
        self.chat = ChatModule(self.config, self.storage)

    def tearDown(self):
        """测试后清理。"""
        self.storage.flush()
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_create_session(self):
        """测试创建会话。"""
        session = self.chat.create_session(title="测试会话")
        self.assertIsNotNone(session)
        self.assertEqual(session["title"], "测试会话")
        self.assertIn("_id", session)
        self.assertEqual(self.chat.current_session_id, session["_id"])

    def test_create_session_auto_title(self):
        """测试自动生成会话标题。"""
        session = self.chat.create_session()
        self.assertIsNotNone(session)
        self.assertIn("会话", session["title"])

    def test_create_session_with_system_prompt(self):
        """测试创建带系统提示词的会话。"""
        prompt = "你是一个翻译助手"
        session = self.chat.create_session(system_prompt=prompt)
        self.assertEqual(session["system_prompt"], prompt)

    def test_delete_session(self):
        """测试删除会话。"""
        session = self.chat.create_session(title="待删除")
        session_id = session["_id"]
        result = self.chat.delete_session(session_id)

        self.assertTrue(result)
        self.assertIsNone(self.chat.get_session(session_id))

    def test_delete_session_clears_messages(self):
        """测试删除会话时清除消息。"""
        session = self.chat.create_session()
        session_id = session["_id"]
        self.chat.add_message("user", "Hello")
        self.chat.add_message("assistant", "Hi there")

        self.chat.delete_session(session_id)
        messages = self.chat.get_messages(session_id)
        self.assertEqual(len(messages), 0)

    def test_switch_session(self):
        """测试切换会话。"""
        s1 = self.chat.create_session(title="会话1")
        s2 = self.chat.create_session(title="会话2")

        self.chat.switch_session(s1["_id"])
        self.assertEqual(self.chat.current_session_id, s1["_id"])

        self.chat.switch_session(s2["_id"])
        self.assertEqual(self.chat.current_session_id, s2["_id"])

    def test_switch_nonexistent_session(self):
        """测试切换到不存在的会话。"""
        result = self.chat.switch_session("nonexistent")
        self.assertFalse(result)

    def test_list_sessions(self):
        """测试列出会话。"""
        self.chat.create_session(title="会话A")
        self.chat.create_session(title="会话B")
        self.chat.create_session(title="会话C")

        sessions = self.chat.list_sessions()
        self.assertEqual(len(sessions), 3)

    def test_list_sessions_with_limit(self):
        """测试限制列出会话数量。"""
        for i in range(10):
            self.chat.create_session(title=f"会话{i}")

        sessions = self.chat.list_sessions(limit=5)
        self.assertEqual(len(sessions), 5)

    def test_add_message(self):
        """测试添加消息。"""
        session = self.chat.create_session()
        msg = self.chat.add_message("user", "你好")

        self.assertIsNotNone(msg)
        self.assertEqual(msg["role"], "user")
        self.assertEqual(msg["content"], "你好")

    def test_add_message_without_session(self):
        """测试无活跃会话时添加消息。"""
        self.chat.current_session_id = None
        msg = self.chat.add_message("user", "test")
        self.assertIsNone(msg)

    def test_get_messages(self):
        """测试获取消息列表。"""
        session = self.chat.create_session()
        self.chat.add_message("user", "消息1")
        self.chat.add_message("assistant", "消息2")
        self.chat.add_message("user", "消息3")

        messages = self.chat.get_messages()
        self.assertEqual(len(messages), 3)
        self.assertEqual(messages[0]["role"], "user")

    def test_get_context_messages(self):
        """测试获取上下文消息。"""
        session = self.chat.create_session(system_prompt="系统提示")
        self.chat.add_message("user", "用户消息")
        self.chat.add_message("assistant", "助手回复")

        context = self.chat.get_context_messages()
        self.assertEqual(len(context), 3)
        self.assertEqual(context[0]["role"], "system")
        self.assertEqual(context[0]["content"], "系统提示")

    def test_update_system_prompt(self):
        """测试更新系统提示词。"""
        session = self.chat.create_session()
        result = self.chat.update_system_prompt("新的提示词")

        self.assertTrue(result)
        updated = self.chat.get_session()
        self.assertEqual(updated["system_prompt"], "新的提示词")

    def test_rename_session(self):
        """测试重命名会话。"""
        session = self.chat.create_session(title="旧标题")
        result = self.chat.rename_session("新标题")

        self.assertTrue(result)
        updated = self.chat.get_session()
        self.assertEqual(updated["title"], "新标题")

    def test_clear_history(self):
        """测试清空对话历史。"""
        session = self.chat.create_session()
        self.chat.add_message("user", "消息1")
        self.chat.add_message("assistant", "消息2")

        result = self.chat.clear_history()
        self.assertTrue(result)

        messages = self.chat.get_messages()
        self.assertEqual(len(messages), 0)

        updated = self.chat.get_session()
        self.assertEqual(updated["message_count"], 0)

    def test_export_session(self):
        """测试导出会话。"""
        session = self.chat.create_session(title="导出测试")
        self.chat.add_message("user", "测试消息")

        export_path = os.path.join(self.test_dir, "export.md")
        result = self.chat.export_session(output_path=export_path)

        self.assertIsNotNone(result)
        self.assertTrue(os.path.exists(result))

        with open(result, "r") as f:
            content = f.read()
        self.assertIn("测试消息", content)

    def test_export_session_no_session(self):
        """测试无会话时导出。"""
        self.chat.current_session_id = None
        result = self.chat.export_session()
        self.assertIsNone(result)

    def test_get_stats(self):
        """测试获取统计信息。"""
        self.chat.create_session(title="统计测试")
        self.chat.add_message("user", "消息")

        stats = self.chat.get_stats()
        self.assertEqual(stats["total_sessions"], 1)
        self.assertEqual(stats["total_messages"], 1)
        self.assertIsNotNone(stats["current_session_id"])


if __name__ == "__main__":
    unittest.main()
