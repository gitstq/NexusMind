"""
AI对话模块

提供多轮对话管理、会话列表管理、对话历史持久化、
系统提示词管理、上下文窗口管理和对话导出功能。
"""

import copy
from typing import Any, Dict, Generator, List, Optional, Tuple

from nexusmind.core.config import Config
from nexusmind.core.storage import Storage
from nexusmind.core.utils import (
    count_tokens_estimate,
    generate_id,
    get_timestamp,
    read_text_file,
    write_text_file,
)

COLLECTION_SESSIONS = "chat_sessions"
COLLECTION_MESSAGES = "chat_messages"


class ChatModule:
    """AI对话模块。

    管理多轮对话、会话创建/删除/切换、对话历史持久化、
    系统提示词管理和上下文窗口管理。

    Attributes:
        config: 配置管理器。
        storage: 存储引擎。
        current_session_id: 当前活跃会话ID。
    """

    def __init__(self, config: Config, storage: Storage) -> None:
        """初始化对话模块。

        Args:
            config: 配置管理器实例。
            storage: 存储引擎实例。
        """
        self.config = config
        self.storage = storage
        self.current_session_id: Optional[str] = None
        self._max_context_messages: int = config.get(
            "chat.max_context_messages", 20
        )
        self._max_context_tokens: int = config.get(
            "chat.max_context_tokens", 4000
        )
        self._default_system_prompt: str = config.get(
            "chat.default_system_prompt", "You are a helpful AI assistant."
        )

    def create_session(
        self,
        title: str = "",
        system_prompt: str = "",
    ) -> Dict[str, Any]:
        """创建新的对话会话。

        Args:
            title: 会话标题。
            system_prompt: 系统提示词。

        Returns:
            会话数据字典。
        """
        session_id = generate_id("ses")
        if not title:
            title = f"会话 {get_timestamp()}"

        session = {
            "title": title,
            "system_prompt": system_prompt or self._default_system_prompt,
            "message_count": 0,
            "total_tokens": 0,
            "provider": self.config.get("default_provider", "openai"),
            "model": self.config.get_default_model(),
        }

        self.storage.create(COLLECTION_SESSIONS, session, session_id)
        self.current_session_id = session_id
        return self.storage.read(COLLECTION_SESSIONS, session_id) or session

    def delete_session(self, session_id: str) -> bool:
        """删除对话会话及其所有消息。

        Args:
            session_id: 会话ID。

        Returns:
            删除成功返回True，失败返回False。
        """
        messages = self.storage.find(
            COLLECTION_MESSAGES, {"session_id": session_id}
        )
        for msg in messages:
            msg_id = msg.get("_id", "")
            if msg_id:
                self.storage.delete(COLLECTION_MESSAGES, msg_id)

        result = self.storage.delete(COLLECTION_SESSIONS, session_id)
        if self.current_session_id == session_id:
            self.current_session_id = None
        return result

    def switch_session(self, session_id: str) -> bool:
        """切换当前活跃会话。

        Args:
            session_id: 目标会话ID。

        Returns:
            切换成功返回True，会话不存在返回False。
        """
        session = self.storage.read(COLLECTION_SESSIONS, session_id)
        if session is None:
            return False
        self.current_session_id = session_id
        return True

    def list_sessions(
        self, limit: int = 20, sort_by: str = "_created_at", reverse: bool = True
    ) -> List[Dict[str, Any]]:
        """列出所有对话会话。

        Args:
            limit: 最大返回数量。
            sort_by: 排序字段。
            reverse: 是否倒序排列。

        Returns:
            会话列表。
        """
        return self.storage.list_all(
            COLLECTION_SESSIONS, sort_by=sort_by, reverse=reverse, limit=limit
        )

    def get_session(self, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """获取会话信息。

        Args:
            session_id: 会话ID。为None时使用当前会话。

        Returns:
            会话数据字典，不存在返回None。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return None
        return self.storage.read(COLLECTION_SESSIONS, sid)

    def add_message(
        self,
        role: str,
        content: str,
        session_id: Optional[str] = None,
        tokens: int = 0,
    ) -> Optional[Dict[str, Any]]:
        """添加消息到会话。

        Args:
            role: 消息角色（user/assistant/system）。
            content: 消息内容。
            session_id: 会话ID。为None时使用当前会话。
            tokens: 消息token数量。

        Returns:
            消息数据字典，失败返回None。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return None

        session = self.storage.read(COLLECTION_SESSIONS, sid)
        if session is None:
            return None

        if tokens == 0:
            tokens = count_tokens_estimate(content)

        message = {
            "session_id": sid,
            "role": role,
            "content": content,
            "tokens": tokens,
        }

        msg_record = self.storage.create(COLLECTION_MESSAGES, message)
        if msg_record:
            msg_count = session.get("message_count", 0) + 1
            total_tokens = session.get("total_tokens", 0) + tokens
            self.storage.update(COLLECTION_SESSIONS, sid, {
                "message_count": msg_count,
                "total_tokens": total_tokens,
            })

            if role == "user" and msg_count <= 2:
                title = content[:50].replace("\n", " ")
                self.storage.update(COLLECTION_SESSIONS, sid, {"title": title})

            return self.storage.read(COLLECTION_MESSAGES, msg_record)
        return None

    def get_messages(
        self,
        session_id: Optional[str] = None,
        limit: int = 0,
    ) -> List[Dict[str, Any]]:
        """获取会话的消息列表。

        Args:
            session_id: 会话ID。为None时使用当前会话。
            limit: 最大返回数量，0表示不限制。

        Returns:
            消息列表（按创建时间排序）。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return []

        messages = self.storage.find(COLLECTION_MESSAGES, {"session_id": sid})
        messages.sort(key=lambda m: m.get("_created_at", ""))
        if limit > 0:
            messages = messages[-limit:]
        return messages

    def get_context_messages(
        self,
        session_id: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """获取用于LLM调用的上下文消息列表。

        自动管理上下文窗口，根据消息数量和token数量进行截断。

        Args:
            session_id: 会话ID。为None时使用当前会话。

        Returns:
            格式化的消息列表，每条包含 'role' 和 'content'。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return []

        session = self.storage.read(COLLECTION_SESSIONS, sid)
        if session is None:
            return []

        messages = self.get_messages(sid)
        result: List[Dict[str, str]] = []

        system_prompt = session.get("system_prompt", "")
        if system_prompt:
            result.append({"role": "system", "content": system_prompt})

        total_tokens = count_tokens_estimate(system_prompt) if system_prompt else 0
        selected: List[Dict[str, str]] = []

        for msg in reversed(messages):
            content = msg.get("content", "")
            tokens = count_tokens_estimate(content)
            if total_tokens + tokens > self._max_context_tokens:
                break
            selected.insert(0, {"role": msg.get("role", "user"), "content": content})
            total_tokens += tokens

        while len(selected) > self._max_context_messages:
            selected.pop(0)

        result.extend(selected)
        return result

    def update_system_prompt(
        self,
        system_prompt: str,
        session_id: Optional[str] = None,
    ) -> bool:
        """更新会话的系统提示词。

        Args:
            system_prompt: 新的系统提示词。
            session_id: 会话ID。为None时使用当前会话。

        Returns:
            更新成功返回True，失败返回False。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return False
        return self.storage.update(
            COLLECTION_SESSIONS, sid, {"system_prompt": system_prompt}
        )

    def rename_session(
        self, title: str, session_id: Optional[str] = None
    ) -> bool:
        """重命名会话。

        Args:
            title: 新标题。
            session_id: 会话ID。为None时使用当前会话。

        Returns:
            更新成功返回True，失败返回False。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return False
        return self.storage.update(COLLECTION_SESSIONS, sid, {"title": title})

    def clear_history(self, session_id: Optional[str] = None) -> bool:
        """清空会话的对话历史。

        Args:
            session_id: 会话ID。为None时使用当前会话。

        Returns:
            清空成功返回True，失败返回False。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return False

        messages = self.storage.find(COLLECTION_MESSAGES, {"session_id": sid})
        for msg in messages:
            msg_id = msg.get("_id", "")
            if msg_id:
                self.storage.delete(COLLECTION_MESSAGES, msg_id)

        return self.storage.update(
            COLLECTION_SESSIONS, sid, {"message_count": 0, "total_tokens": 0}
        )

    def export_session(
        self,
        session_id: Optional[str] = None,
        output_path: str = "",
    ) -> Optional[str]:
        """导出会话为Markdown格式。

        Args:
            session_id: 会话ID。为None时使用当前会话。
            output_path: 输出文件路径。为空时自动生成。

        Returns:
            导出文件路径，失败返回None。
        """
        sid = session_id or self.current_session_id
        if not sid:
            return None

        session = self.storage.read(COLLECTION_SESSIONS, sid)
        if session is None:
            return None

        messages = self.get_messages(sid)
        title = session.get("title", "对话导出")

        lines: List[str] = []
        lines.append(f"# {title}")
        lines.append("")
        lines.append(f"- **创建时间**: {session.get('_created_at', 'N/A')}")
        lines.append(f"- **更新时间**: {session.get('_updated_at', 'N/A')}")
        lines.append(f"- **消息数量**: {session.get('message_count', 0)}")
        lines.append(f"- **模型**: {session.get('model', 'N/A')}")
        lines.append("")
        lines.append("---")
        lines.append("")

        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            role_label = {
                "user": "用户",
                "assistant": "助手",
                "system": "系统",
            }.get(role, role)
            lines.append(f"### {role_label}")
            lines.append("")
            lines.append(content)
            lines.append("")
            lines.append("---")
            lines.append("")

        markdown = "\n".join(lines)

        if not output_path:
            output_path = f"chat_{sid}.md"

        if write_text_file(output_path, markdown):
            return output_path
        return None

    def get_stats(self) -> Dict[str, Any]:
        """获取对话模块统计信息。

        Returns:
            统计信息字典。
        """
        sessions = self.list_sessions(limit=0)
        total_messages = sum(s.get("message_count", 0) for s in sessions)
        total_tokens = sum(s.get("total_tokens", 0) for s in sessions)

        return {
            "total_sessions": len(sessions),
            "total_messages": total_messages,
            "total_tokens": total_tokens,
            "current_session_id": self.current_session_id,
        }
