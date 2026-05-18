"""
LLM统一接口模块

提供统一的LLM调用接口，支持OpenAI、Anthropic、DeepSeek、Ollama
等多种后端，支持流式输出、Token计数与成本估算、错误处理与重试。
"""

import json
import os
import time
import urllib.request
import urllib.error
import urllib.parse
from abc import ABC, abstractmethod
from typing import Any, Dict, Generator, List, Optional, Tuple

from nexusmind.core.config import Config
from nexusmind.core.utils import count_tokens_estimate


class LLMError(Exception):
    """LLM调用异常基类。"""

    def __init__(self, message: str, provider: str = "", code: int = 0) -> None:
        """初始化LLM异常。

        Args:
            message: 错误信息。
            provider: 提供商名称。
            code: 错误代码。
        """
        self.provider = provider
        self.code = code
        super().__init__(f"[{provider}] {message}" if provider else message)


class RateLimitError(LLMError):
    """速率限制错误。"""
    pass


class AuthenticationError(LLMError):
    """认证错误。"""
    pass


class LLMResponse:
    """LLM响应封装类。

    Attributes:
        content: 响应文本内容。
        model: 使用的模型名称。
        provider: 提供商名称。
        input_tokens: 输入token数量。
        output_tokens: 输出token数量。
        total_tokens: 总token数量。
        cost: 估算成本（美元）。
        finish_reason: 完成原因。
        raw_response: 原始响应数据。
    """

    def __init__(
        self,
        content: str,
        model: str = "",
        provider: str = "",
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost: float = 0.0,
        finish_reason: str = "",
        raw_response: Optional[Dict[str, Any]] = None,
    ) -> None:
        """初始化LLM响应。

        Args:
            content: 响应文本内容。
            model: 使用的模型名称。
            provider: 提供商名称。
            input_tokens: 输入token数量。
            output_tokens: 输出token数量。
            cost: 估算成本。
            finish_reason: 完成原因。
            raw_response: 原始响应数据。
        """
        self.content = content
        self.model = model
        self.provider = provider
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.total_tokens = input_tokens + output_tokens
        self.cost = cost
        self.finish_reason = finish_reason
        self.raw_response = raw_response or {}

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。

        Returns:
            包含所有属性的字典。
        """
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "cost": self.cost,
            "finish_reason": self.finish_reason,
        }


class LLMProvider(ABC):
    """LLM提供商抽象基类。

    所有LLM提供商必须实现此接口。
    """

    def __init__(self, config: Config, provider_name: str) -> None:
        """初始化LLM提供商。

        Args:
            config: 配置管理器实例。
            provider_name: 提供商名称。
        """
        self.config = config
        self.provider_name = provider_name
        self.provider_config = config.get_provider_config(provider_name)
        self.base_url = self.provider_config.get("base_url", "")
        self.api_key = config.get_api_key(provider_name) or ""
        self.default_model = config.get_default_model(provider_name)
        self.max_retries = 3
        self.retry_delay = 1.0

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送聊天请求。

        Args:
            messages: 消息列表，每条消息包含 'role' 和 'content'。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。
            **kwargs: 其他参数。

        Returns:
            LLM响应对象。
        """
        ...

    @abstractmethod
    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """流式发送聊天请求。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。
            **kwargs: 其他参数。

        Yields:
            流式输出的文本片段。
        """
        ...

    def _make_request(
        self,
        url: str,
        data: Dict[str, Any],
        headers: Dict[str, str],
        timeout: int = 60,
    ) -> Dict[str, Any]:
        """发送HTTP请求到LLM API。

        Args:
            url: 请求URL。
            data: 请求数据。
            headers: 请求头。
            timeout: 超时时间（秒）。

        Returns:
            响应JSON数据。

        Raises:
            LLMError: 请求失败。
        """
        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                body = json.dumps(data).encode("utf-8")
                req = urllib.request.Request(url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    response_data = json.loads(resp.read().decode("utf-8"))
                    return response_data
            except urllib.error.HTTPError as e:
                status_code = e.code
                try:
                    error_body = json.loads(e.read().decode("utf-8"))
                    error_msg = error_body.get("error", {}).get("message", str(e))
                except Exception:
                    error_msg = str(e)

                if status_code == 429:
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay * (attempt + 1))
                        continue
                    raise RateLimitError(error_msg, self.provider_name, status_code)
                elif status_code == 401 or status_code == 403:
                    raise AuthenticationError(error_msg, self.provider_name, status_code)
                else:
                    raise LLMError(error_msg, self.provider_name, status_code)
            except urllib.error.URLError as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise LLMError(f"网络错误: {e.reason}", self.provider_name)
            except (json.JSONDecodeError, OSError) as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise LLMError(f"请求失败: {e}", self.provider_name)

        raise LLMError(
            f"请求失败，已重试{self.max_retries}次: {last_error}",
            self.provider_name,
        )

    def _estimate_cost(
        self, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        """估算API调用成本。

        Args:
            model: 模型名称。
            input_tokens: 输入token数量。
            output_tokens: 输出token数量。

        Returns:
            估算成本（美元）。
        """
        model_config = self.config.get_model_config(self.provider_name, model)
        cost_input = model_config.get("cost_per_1k_input", 0.0)
        cost_output = model_config.get("cost_per_1k_output", 0.0)
        return (input_tokens * cost_input + output_tokens * cost_output) / 1000

    def _estimate_tokens(self, text: str) -> int:
        """估算文本的token数量。

        Args:
            text: 输入文本。

        Returns:
            估算的token数量。
        """
        return count_tokens_estimate(text)


class OpenAIProvider(LLMProvider):
    """OpenAI API提供商（兼容OpenAI API格式的服务，包括DeepSeek）。

    支持所有使用OpenAI兼容API的服务。
    """

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送OpenAI兼容的聊天请求。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Returns:
            LLM响应对象。
        """
        model = model or self.default_model
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        payload.update(kwargs)

        input_tokens = sum(self._estimate_tokens(m.get("content", "")) for m in messages)
        response_data = self._make_request(url, payload, headers)

        try:
            choice = response_data["choices"][0]
            content = choice.get("message", {}).get("content", "")
            usage = response_data.get("usage", {})
            output_tokens = usage.get("completion_tokens", self._estimate_tokens(content))
            input_tokens = usage.get("prompt_tokens", input_tokens)
            finish_reason = choice.get("finish_reason", "")
            cost = self._estimate_cost(model, input_tokens, output_tokens)

            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                finish_reason=finish_reason,
                raw_response=response_data,
            )
        except (KeyError, IndexError) as e:
            raise LLMError(f"解析响应失败: {e}", self.provider_name)

    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """流式发送OpenAI兼容的聊天请求。

        由于标准库不支持SSE，此处退化为非流式调用后逐字符输出。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Yields:
            文本片段。
        """
        response = self.chat(messages, model, temperature, max_tokens, **kwargs)
        words = response.content.split()
        for i, word in enumerate(words):
            if i > 0:
                yield " "
            yield word


class AnthropicProvider(LLMProvider):
    """Anthropic Claude API提供商。"""

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送Anthropic聊天请求。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Returns:
            LLM响应对象。
        """
        model = model or self.default_model
        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        system_prompt = ""
        filtered_messages = []
        for msg in messages:
            if msg.get("role") == "system":
                system_prompt = msg.get("content", "")
            else:
                filtered_messages.append(msg)

        payload = {
            "model": model,
            "messages": filtered_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if system_prompt:
            payload["system"] = system_prompt
        payload.update(kwargs)

        input_tokens = sum(self._estimate_tokens(m.get("content", "")) for m in messages)
        if system_prompt:
            input_tokens += self._estimate_tokens(system_prompt)

        response_data = self._make_request(url, payload, headers)

        try:
            content_blocks = response_data.get("content", [])
            content = "".join(
                block.get("text", "") for block in content_blocks if block.get("type") == "text"
            )
            usage = response_data.get("usage", {})
            output_tokens = usage.get("output_tokens", self._estimate_tokens(content))
            input_tokens = usage.get("input_tokens", input_tokens)
            finish_reason = response_data.get("stop_reason", "")
            cost = self._estimate_cost(model, input_tokens, output_tokens)

            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                finish_reason=finish_reason,
                raw_response=response_data,
            )
        except (KeyError, IndexError) as e:
            raise LLMError(f"解析响应失败: {e}", self.provider_name)

    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """流式发送Anthropic聊天请求。

        由于标准库不支持SSE，此处退化为非流式调用后逐字符输出。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Yields:
            文本片段。
        """
        response = self.chat(messages, model, temperature, max_tokens, **kwargs)
        words = response.content.split()
        for i, word in enumerate(words):
            if i > 0:
                yield " "
            yield word


class OllamaProvider(LLMProvider):
    """Ollama本地模型提供商。"""

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        """发送Ollama聊天请求。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Returns:
            LLM响应对象。
        """
        model = model or self.default_model
        url = f"{self.base_url}/api/chat"
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        payload.update(kwargs)

        response_data = self._make_request(url, payload, headers)

        try:
            content = response_data.get("message", {}).get("content", "")
            input_tokens = self._estimate_tokens(
                " ".join(m.get("content", "") for m in messages)
            )
            output_tokens = self._estimate_tokens(content)
            cost = self._estimate_cost(model, input_tokens, output_tokens)

            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost=cost,
                finish_reason="stop",
                raw_response=response_data,
            )
        except (KeyError, IndexError) as e:
            raise LLMError(f"解析响应失败: {e}", self.provider_name)

    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> Generator[str, None, None]:
        """流式发送Ollama聊天请求。

        Args:
            messages: 消息列表。
            model: 模型名称。
            temperature: 温度参数。
            max_tokens: 最大生成token数。

        Yields:
            文本片段。
        """
        model = model or self.default_model
        url = f"{self.base_url}/api/chat"
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        payload.update(kwargs)

        try:
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=120) as resp:
                buffer = ""
                while True:
                    chunk = resp.read(1)
                    if not chunk:
                        break
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
                            if data.get("done", False):
                                return
                        except json.JSONDecodeError:
                            continue
        except urllib.error.URLError as e:
            raise LLMError(f"连接Ollama失败: {e.reason}", self.provider_name)


class LLMFactory:
    """LLM提供商工厂类。

    根据配置创建对应的LLM提供商实例。
    """

    _providers: Dict[str, type] = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "ollama": OllamaProvider,
    }

    @classmethod
    def create(
        cls, config: Config, provider_name: Optional[str] = None
    ) -> LLMProvider:
        """创建LLM提供商实例。

        Args:
            config: 配置管理器。
            provider_name: 提供商名称。为None时使用默认提供商。

        Returns:
            LLM提供商实例。

        Raises:
            ValueError: 提供商名称无效。
        """
        if provider_name is None:
            provider_name = config.get("default_provider", "openai")

        provider_class = cls._providers.get(provider_name)
        if provider_class is None:
            if provider_name == "deepseek":
                provider = OpenAIProvider(config, "deepseek")
                return provider
            available = list(cls._providers.keys()) + ["deepseek"]
            raise ValueError(
                f"不支持的提供商 '{provider_name}'，可用: {available}"
            )

        return provider_class(config, provider_name)

    @classmethod
    def register_provider(cls, name: str, provider_class: type) -> None:
        """注册自定义LLM提供商。

        Args:
            name: 提供商名称。
            provider_class: 提供商类（必须继承LLMProvider）。
        """
        if not issubclass(provider_class, LLMProvider):
            raise TypeError("提供商类必须继承LLMProvider")
        cls._providers[name] = provider_class
