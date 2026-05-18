"""配置管理模块测试"""

import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from nexusmind.core.config import Config, DEFAULT_CONFIG


class TestConfig(unittest.TestCase):
    """Config类的测试用例。"""

    def setUp(self):
        """测试前准备：创建临时目录。"""
        self.test_dir = tempfile.mkdtemp()
        self.config = Config(config_dir=self.test_dir)

    def tearDown(self):
        """测试后清理：删除临时目录。"""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_init_creates_config_file(self):
        """测试初始化时创建配置文件。"""
        self.assertTrue(
            os.path.exists(self.config.config_path),
            "配置文件应该被创建"
        )

    def test_init_loads_existing_config(self):
        """测试初始化时加载已有配置。"""
        custom_config = {"default_provider": "anthropic"}
        with open(self.config.config_path, "w") as f:
            json.dump(custom_config, f)

        config = Config(config_dir=self.test_dir)
        self.assertEqual(
            config.get("default_provider"),
            "anthropic",
            "应该加载已有配置"
        )

    def test_get_default_value(self):
        """测试获取默认值。"""
        value = self.config.get("nonexistent.key", "default_val")
        self.assertEqual(value, "default_val")

    def test_get_nested_value(self):
        """测试获取嵌套配置值。"""
        value = self.config.get("providers.openai.base_url")
        self.assertEqual(value, "https://api.openai.com/v1")

    def test_set_value(self):
        """测试设置配置值。"""
        result = self.config.set("default_provider", "anthropic")
        self.assertTrue(result)
        self.assertEqual(self.config.get("default_provider"), "anthropic")

    def test_set_nested_value(self):
        """测试设置嵌套配置值。"""
        result = self.config.set("chat.max_context_messages", 50)
        self.assertTrue(result)
        self.assertEqual(self.config.get("chat.max_context_messages"), 50)

    def test_get_api_key_from_config(self):
        """测试从配置获取API密钥。"""
        self.config.set("providers.openai.api_key", "sk-test-key")
        key = self.config.get_api_key("openai")
        self.assertEqual(key, "sk-test-key")

    def test_get_api_key_from_env(self):
        """测试从环境变量获取API密钥。"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-env-key"}):
            key = self.config.get_api_key("openai")
            self.assertEqual(key, "sk-env-key")

    def test_get_api_key_missing(self):
        """测试API密钥不存在时返回None。"""
        self.config.set("providers.openai.api_key", "")
        with patch.dict(os.environ, {}, clear=True):
            key = self.config.get_api_key("openai")
            self.assertIsNone(key)

    def test_list_providers(self):
        """测试列出所有提供商。"""
        providers = self.config.list_providers()
        self.assertIn("openai", providers)
        self.assertIn("anthropic", providers)
        self.assertIn("deepseek", providers)
        self.assertIn("ollama", providers)

    def test_list_models(self):
        """测试列出提供商的模型。"""
        models = self.config.list_models("openai")
        self.assertIn("gpt-3.5-turbo", models)
        self.assertIn("gpt-4", models)

    def test_get_default_model(self):
        """测试获取默认模型。"""
        model = self.config.get_default_model("openai")
        self.assertEqual(model, "gpt-3.5-turbo")

    def test_get_base_url(self):
        """测试获取API基础URL。"""
        url = self.config.get_base_url("openai")
        self.assertEqual(url, "https://api.openai.com/v1")

    def test_get_data_dir(self):
        """测试获取数据目录路径。"""
        data_dir = self.config.get_data_dir()
        self.assertTrue(data_dir.endswith("data"))

    def test_validate_valid_config(self):
        """测试验证有效配置。"""
        errors = self.config.validate()
        self.assertEqual(len(errors), 0, "默认配置应该有效")

    def test_validate_invalid_provider(self):
        """测试验证无效提供商。"""
        self.config.set("default_provider", "nonexistent")
        errors = self.config.validate()
        self.assertTrue(any("nonexistent" in e for e in errors))

    def test_reset(self):
        """测试重置配置。"""
        self.config.set("default_provider", "anthropic")
        result = self.config.reset()
        self.assertTrue(result)
        self.assertEqual(self.config.get("default_provider"), "openai")

    def test_to_dict(self):
        """测试获取配置字典。"""
        config_dict = self.config.to_dict()
        self.assertIsInstance(config_dict, dict)
        self.assertIn("providers", config_dict)
        self.assertIn("theme", config_dict)

    def test_get_theme(self):
        """测试获取主题配置。"""
        theme = self.config.get_theme()
        self.assertIn("name", theme)
        self.assertIn("primary_color", theme)


if __name__ == "__main__":
    unittest.main()
