"""
配置管理模块

支持多LLM后端配置（OpenAI/Anthropic/DeepSeek/Ollama），
使用JSON格式配置文件，支持环境变量读取API密钥。
"""

import json
import os
import copy
from typing import Any, Dict, List, Optional, Union

from nexusmind.core.utils import ensure_directory, safe_json_loads, safe_json_dumps


# 默认配置
DEFAULT_CONFIG: Dict[str, Any] = {
    "version": "1.0.0",
    "default_provider": "openai",
    "default_model": "gpt-3.5-turbo",
    "providers": {
        "openai": {
            "api_key": "",
            "api_key_env": "OPENAI_API_KEY",
            "base_url": "https://api.openai.com/v1",
            "models": {
                "default": "gpt-3.5-turbo",
                "gpt-3.5-turbo": {"max_tokens": 4096, "cost_per_1k_input": 0.0015, "cost_per_1k_output": 0.002},
                "gpt-4": {"max_tokens": 8192, "cost_per_1k_input": 0.03, "cost_per_1k_output": 0.06},
                "gpt-4-turbo": {"max_tokens": 128000, "cost_per_1k_input": 0.01, "cost_per_1k_output": 0.03},
            },
        },
        "anthropic": {
            "api_key": "",
            "api_key_env": "ANTHROPIC_API_KEY",
            "base_url": "https://api.anthropic.com",
            "models": {
                "default": "claude-3-haiku-20240307",
                "claude-3-haiku-20240307": {"max_tokens": 200000, "cost_per_1k_input": 0.00025, "cost_per_1k_output": 0.00125},
                "claude-3-sonnet-20240229": {"max_tokens": 200000, "cost_per_1k_input": 0.003, "cost_per_1k_output": 0.015},
                "claude-3-opus-20240229": {"max_tokens": 200000, "cost_per_1k_input": 0.015, "cost_per_1k_output": 0.075},
            },
        },
        "deepseek": {
            "api_key": "",
            "api_key_env": "DEEPSEEK_API_KEY",
            "base_url": "https://api.deepseek.com/v1",
            "models": {
                "default": "deepseek-chat",
                "deepseek-chat": {"max_tokens": 32768, "cost_per_1k_input": 0.001, "cost_per_1k_output": 0.002},
                "deepseek-coder": {"max_tokens": 16384, "cost_per_1k_input": 0.001, "cost_per_1k_output": 0.002},
            },
        },
        "ollama": {
            "api_key": "",
            "api_key_env": "",
            "base_url": "http://localhost:11434",
            "models": {
                "default": "llama3",
                "llama3": {"max_tokens": 8192, "cost_per_1k_input": 0.0, "cost_per_1k_output": 0.0},
                "codellama": {"max_tokens": 16384, "cost_per_1k_input": 0.0, "cost_per_1k_output": 0.0},
                "mistral": {"max_tokens": 32768, "cost_per_1k_input": 0.0, "cost_per_1k_output": 0.0},
            },
        },
    },
    "theme": {
        "name": "default",
        "primary_color": "cyan",
        "secondary_color": "blue",
        "success_color": "green",
        "warning_color": "yellow",
        "error_color": "red",
        "info_color": "white",
    },
    "storage": {
        "data_dir": "",
        "backup_count": 5,
        "auto_backup": True,
    },
    "chat": {
        "max_context_messages": 20,
        "max_context_tokens": 4000,
        "default_system_prompt": "You are a helpful AI assistant.",
        "stream_output": True,
    },
    "code": {
        "max_file_size": 1048576,
        "exclude_dirs": [".git", "__pycache__", "node_modules", ".venv", "venv", "env"],
        "exclude_extensions": [".pyc", ".pyo", ".so", ".dylib", ".dll"],
    },
    "doc": {
        "summary_max_sentences": 5,
        "keyword_count": 10,
    },
    "knowledge": {
        "max_search_results": 20,
        "min_keyword_length": 2,
    },
}


class Config:
    """配置管理类。

    管理NexusMind的所有配置项，支持从文件加载、保存配置，
    支持环境变量读取API密钥。

    Attributes:
        config_dir: 配置目录路径。
        config_path: 配置文件路径。
        data_dir: 数据目录路径。
        _config: 配置字典。
    """

    def __init__(self, config_dir: Optional[str] = None) -> None:
        """初始化配置管理器。

        Args:
            config_dir: 自定义配置目录路径。为None时使用默认路径。
        """
        if config_dir:
            self.config_dir = os.path.expanduser(config_dir)
        else:
            self.config_dir = os.path.join(os.path.expanduser("~"), ".nexusmind")
        self.config_path = os.path.join(self.config_dir, "config.json")
        self.data_dir = os.path.join(self.config_dir, "data")
        self._config: Dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)
        self._load()

    def _load(self) -> None:
        """从配置文件加载配置。

        如果配置文件不存在，则创建默认配置文件。
        如果配置文件存在，则合并默认配置和用户配置。
        """
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    user_config = json.load(f)
                self._config = self._merge_config(DEFAULT_CONFIG, user_config)
            except (json.JSONDecodeError, IOError, OSError):
                self._save()
        else:
            self._save()

    def _merge_config(
        self, base: Dict[str, Any], override: Dict[str, Any]
    ) -> Dict[str, Any]:
        """深度合并配置字典。

        Args:
            base: 基础配置。
            override: 覆盖配置。

        Returns:
            合并后的配置字典。
        """
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    def _save(self) -> bool:
        """保存配置到文件。

        Returns:
            保存成功返回True，失败返回False。
        """
        try:
            ensure_directory(self.config_dir)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            return True
        except (IOError, OSError, PermissionError):
            return False

    def get(self, key_path: str, default: Any = None) -> Any:
        """获取配置值。

        支持点号分隔的路径，如 'providers.openai.api_key'。

        Args:
            key_path: 配置路径，支持点号分隔。
            default: 配置不存在时的默认值。

        Returns:
            配置值。
        """
        keys = key_path.split(".")
        value: Any = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any) -> bool:
        """设置配置值。

        支持点号分隔的路径，如 'providers.openai.api_key'。

        Args:
            key_path: 配置路径，支持点号分隔。
            value: 要设置的值。

        Returns:
            设置成功返回True，失败返回False。
        """
        keys = key_path.split(".")
        config = self._config
        for key in keys[:-1]:
            if key not in config or not isinstance(config[key], dict):
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
        return self._save()

    def get_api_key(self, provider: str) -> Optional[str]:
        """获取指定LLM提供商的API密钥。

        优先从配置文件读取，如果为空则从环境变量读取。

        Args:
            provider: 提供商名称（openai/anthropic/deepseek/ollama）。

        Returns:
            API密钥字符串，获取失败返回None。
        """
        provider_config = self.get(f"providers.{provider}", {})
        api_key = provider_config.get("api_key", "")
        if api_key:
            return api_key
        env_var = provider_config.get("api_key_env", "")
        if env_var:
            return os.environ.get(env_var)
        return None

    def get_provider_config(self, provider: str) -> Dict[str, Any]:
        """获取指定LLM提供商的完整配置。

        Args:
            provider: 提供商名称。

        Returns:
            提供商配置字典。
        """
        return self.get(f"providers.{provider}", {})

    def get_model_config(self, provider: str, model: str) -> Dict[str, Any]:
        """获取指定模型的配置。

        Args:
            provider: 提供商名称。
            model: 模型名称。

        Returns:
            模型配置字典。
        """
        models = self.get(f"providers.{provider}.models", {})
        return models.get(model, {})

    def get_default_model(self, provider: Optional[str] = None) -> str:
        """获取默认模型名称。

        Args:
            provider: 提供商名称。为None时使用全局默认提供商。

        Returns:
            默认模型名称。
        """
        if provider is None:
            provider = self.get("default_provider", "openai")
        default = self.get(f"providers.{provider}.models.default", "")
        if default:
            return default
        return self.get("default_model", "gpt-3.5-turbo")

    def get_base_url(self, provider: str) -> str:
        """获取指定提供商的API基础URL。

        Args:
            provider: 提供商名称。

        Returns:
            API基础URL字符串。
        """
        return self.get(f"providers.{provider}.base_url", "")

    def get_theme(self) -> Dict[str, str]:
        """获取主题配置。

        Returns:
            主题配置字典。
        """
        return self.get("theme", {})

    def get_data_dir(self) -> str:
        """获取数据目录路径。

        如果配置中指定了自定义数据目录则使用自定义路径，
        否则使用默认路径。

        Returns:
            数据目录的绝对路径。
        """
        custom_dir = self.get("storage.data_dir", "")
        if custom_dir:
            return os.path.expanduser(custom_dir)
        return self.data_dir

    def list_providers(self) -> List[str]:
        """列出所有已配置的LLM提供商。

        Returns:
            提供商名称列表。
        """
        providers = self.get("providers", {})
        return list(providers.keys())

    def list_models(self, provider: str) -> List[str]:
        """列出指定提供商的所有可用模型。

        Args:
            provider: 提供商名称。

        Returns:
            模型名称列表。
        """
        models = self.get(f"providers.{provider}.models", {})
        return [name for name in models.keys() if name != "default"]

    def to_dict(self) -> Dict[str, Any]:
        """获取完整配置字典的副本。

        Returns:
            配置字典。
        """
        return copy.deepcopy(self._config)

    def reset(self) -> bool:
        """重置配置为默认值。

        Returns:
            重置成功返回True，失败返回False。
        """
        self._config = copy.deepcopy(DEFAULT_CONFIG)
        return self._save()

    def validate(self) -> List[str]:
        """验证配置的有效性。

        Returns:
            错误信息列表，为空表示配置有效。
        """
        errors: List[str] = []
        default_provider = self.get("default_provider", "")
        if default_provider not in self.list_providers():
            errors.append(f"默认提供商 '{default_provider}' 不存在")

        for provider in self.list_providers():
            base_url = self.get(f"providers.{provider}.base_url", "")
            if not base_url:
                errors.append(f"提供商 '{provider}' 缺少 base_url 配置")

        theme = self.get("theme", {})
        valid_colors = {
            "black", "red", "green", "yellow", "blue",
            "magenta", "cyan", "white", "default"
        }
        for key in ["primary_color", "secondary_color", "success_color",
                     "warning_color", "error_color"]:
            color = theme.get(key, "")
            if color and color not in valid_colors:
                errors.append(f"主题颜色 '{key}' 的值 '{color}' 无效")

        return errors
