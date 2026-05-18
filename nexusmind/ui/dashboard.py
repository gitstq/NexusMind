"""
TUI仪表板模块

提供NexusMind的主界面，包括顶部状态栏、中间内容区和底部命令栏，
支持模块切换、键盘快捷键和命令历史。
"""

import os
import sys
from typing import Any, Dict, List, Optional

from nexusmind.core.config import Config
from nexusmind.core.storage import Storage
from nexusmind.core.utils import format_file_size, get_timestamp
from nexusmind.modules.chat import ChatModule
from nexusmind.modules.code import CodeModule
from nexusmind.modules.doc import DocModule
from nexusmind.modules.knowledge import KnowledgeModule
from nexusmind.ui.theme import Theme
from nexusmind.ui.widgets import (
    BorderedBox,
    ColoredText,
    InputBox,
    StatusLine,
    Table,
)


class Dashboard:
    """TUI仪表板主界面。

    提供NexusMind的交互式主界面，支持模块切换、命令输入和状态显示。

    Attributes:
        config: 配置管理器。
        storage: 存储引擎。
        theme: 主题实例。
        chat_module: 对话模块。
        code_module: 代码分析模块。
        doc_module: 文档处理模块。
        knowledge_module: 知识管理模块。
        current_module: 当前活跃模块名称。
        running: 是否正在运行。
    """

    MODULES = ["chat", "code", "doc", "knowledge"]

    def __init__(
        self,
        config: Optional[Config] = None,
        storage: Optional[Storage] = None,
    ) -> None:
        """初始化仪表板。

        Args:
            config: 配置管理器。为None时自动创建。
            storage: 存储引擎。为None时自动创建。
        """
        self.config = config or Config()
        self.storage = storage or Storage(
            self.config.get_data_dir(),
            backup_count=self.config.get("storage.backup_count", 5),
            auto_backup=self.config.get("storage.auto_backup", True),
        )

        theme_name = self.config.get("theme.name", "default")
        theme_colors = self.config.get_theme()
        self.theme = Theme(theme_name)
        self.theme.from_config(theme_colors)

        self.chat_module = ChatModule(self.config, self.storage)
        self.code_module = CodeModule(self.config)
        self.doc_module = DocModule(self.config)
        self.knowledge_module = KnowledgeModule(self.config, self.storage)

        self.current_module: str = "chat"
        self.running: bool = True
        self.input_box = InputBox(prompt="nexus> ", theme=self.theme)
        self.ct = ColoredText(self.theme)

    def show_banner(self) -> None:
        """显示欢迎横幅。"""
        width = Theme.get_terminal_size()[0]
        print()
        print(self.theme.bold(self.theme.primary("  _   _            _____                     ")))
        print(self.theme.bold(self.theme.primary("  | \\ | |          / ____|                    ")))
        print(self.theme.bold(self.theme.primary("  |  \\| | _____  _| (___   ___  __ _ _ __     ")))
        print(self.theme.bold(self.theme.primary("  | . ` |/ _ \\ \\/ / \\___ \\ / __|/ _` | '_ \\    ")))
        print(self.theme.bold(self.theme.primary("  | |\\  |  __/>  <  ____) | (__| (_| | | | |   ")))
        print(self.theme.bold(self.theme.primary("  |_| \\_|\\___/_/\\_\\|_____/ \\___|\\__,_|_| |_|   ")))
        print()
        print(self.theme.muted(f"  v{self.config.get('version', '1.0.0')}  |  {self.theme.secondary('NexusMind')} - 轻量级个人AI智能工作台"))
        print(self.theme.muted(f"  {self.theme.dim('输入 help 查看可用命令，输入 quit 退出')}"[:width - 2]))
        print()

    def show_status(self) -> None:
        """显示当前状态信息。"""
        status = StatusLine(self.theme)
        status.clear()
        status.add(f"模块: {self.current_module}", "cyan")
        status.add(f"提供商: {self.config.get('default_provider', 'openai')}", "blue")

        if self.current_module == "chat":
            session_id = self.chat_module.current_session_id
            if session_id:
                session = self.chat_module.get_session()
                title = session.get("title", "N/A") if session else "N/A"
                status.add(f"会话: {title}", "green")
            else:
                status.add("无活跃会话", "yellow")

        status.print()

    def show_help(self) -> None:
        """显示帮助信息。"""
        box = BorderedBox(self.theme, style="round", padding=1)
        content = """
  模块切换:
    chat          切换到AI对话模块
    code          切换到代码分析模块
    doc           切换到文档处理模块
    knowledge     切换到知识管理模块

  通用命令:
    help          显示帮助信息
    status        显示状态信息
    config        显示当前配置
    clear         清屏
    quit / exit   退出程序

  对话模块 (chat):
    new           创建新会话
    sessions      列出所有会话
    switch <id>   切换会话
    export        导出当前会话

  代码分析 (code):
    analyze <path>   分析目录/文件
    tree <path>      显示目录树

  文档处理 (doc):
    summary <file>   提取文档摘要
    keywords <file>  提取关键词
    stats <file>     文本统计
    validate <file>  验证Markdown格式

  知识管理 (knowledge):
    add           添加知识条目
    list          列出知识条目
    search <query> 搜索知识条目
    tags          列出所有标签
    categories    列出所有分类
"""
        box.print(title="NexusMind 命令帮助", content=content)

    def handle_command(self, command: str) -> bool:
        """处理用户输入的命令。

        Args:
            command: 用户输入的命令字符串。

        Returns:
            继续运行返回True，退出返回False。
        """
        command = command.strip()
        if not command:
            return True

        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd in ("quit", "exit"):
            return False

        elif cmd == "help":
            self.show_help()

        elif cmd == "clear":
            Theme.clear_screen()
            self.show_banner()

        elif cmd == "status":
            self.show_status()

        elif cmd == "config":
            self._show_config()

        elif cmd in self.MODULES:
            self.current_module = cmd
            self.ct.print_info(f"已切换到 {cmd} 模块")
            self.show_status()

        elif cmd == "new" and self.current_module == "chat":
            session = self.chat_module.create_session()
            self.ct.print_success(f"创建会话: {session.get('title', 'N/A')} (ID: {session.get('_id', 'N/A')})")

        elif cmd == "sessions" and self.current_module == "chat":
            self._list_sessions()

        elif cmd == "switch" and self.current_module == "chat":
            if args:
                if self.chat_module.switch_session(args.strip()):
                    session = self.chat_module.get_session()
                    self.ct.print_success(f"切换到会话: {session.get('title', 'N/A') if session else 'N/A'}")
                else:
                    self.ct.print_error("会话不存在")
            else:
                self.ct.print_error("用法: switch <session_id>")

        elif cmd == "export" and self.current_module == "chat":
            path = self.chat_module.export_session()
            if path:
                self.ct.print_success(f"会话已导出到: {path}")
            else:
                self.ct.print_error("导出失败，请先创建会话")

        elif cmd == "analyze" and self.current_module == "code":
            if args:
                self._analyze_code(args.strip())
            else:
                self.ct.print_error("用法: analyze <path>")

        elif cmd == "tree" and self.current_module == "code":
            if args:
                tree = self.code_module.generate_tree(args.strip())
                print(tree)
            else:
                self.ct.print_error("用法: tree <path>")

        elif cmd == "summary" and self.current_module == "doc":
            if args:
                self._show_summary(args.strip())
            else:
                self.ct.print_error("用法: summary <file>")

        elif cmd == "keywords" and self.current_module == "doc":
            if args:
                self._show_keywords(args.strip())
            else:
                self.ct.print_error("用法: keywords <file>")

        elif cmd == "stats" and self.current_module == "doc":
            if args:
                self._show_doc_stats(args.strip())
            else:
                self.ct.print_error("用法: stats <file>")

        elif cmd == "validate" and self.current_module == "doc":
            if args:
                self._validate_doc(args.strip())
            else:
                self.ct.print_error("用法: validate <file>")

        elif cmd == "add" and self.current_module == "knowledge":
            self._add_knowledge()

        elif cmd == "list" and self.current_module == "knowledge":
            self._list_knowledge()

        elif cmd == "search" and self.current_module == "knowledge":
            if args:
                self._search_knowledge(args.strip())
            else:
                self.ct.print_error("用法: search <query>")

        elif cmd == "tags" and self.current_module == "knowledge":
            self._list_tags()

        elif cmd == "categories" and self.current_module == "knowledge":
            self._list_categories()

        else:
            if self.current_module == "chat":
                self._handle_chat_input(command)
            else:
                self.ct.print_warning(f"未知命令: {cmd}，输入 help 查看帮助")

        return True

    def _handle_chat_input(self, text: str) -> None:
        """处理对话模块的自由输入。

        Args:
            text: 用户输入的文本。
        """
        if not self.chat_module.current_session_id:
            session = self.chat_module.create_session()
            self.ct.print_info(f"自动创建会话: {session.get('title', 'N/A')}")

        self.chat_module.add_message("user", text)

        try:
            from nexusmind.core.llm import LLMFactory
            provider = LLMFactory.create(self.config)
            messages = self.chat_module.get_context_messages()
            if messages:
                self.ct.print_info("正在思考...")
                response = provider.chat(messages)
                self.chat_module.add_message(
                    "assistant",
                    response.content,
                    tokens=response.output_tokens,
                )
                print()
                print(self.theme.primary("  助手:"))
                print(f"  {response.content}")
                if response.total_tokens > 0:
                    print(self.theme.muted(
                        f"  [tokens: {response.total_tokens}, cost: ${response.cost:.4f}]"
                    ))
                print()
            else:
                self.ct.print_warning("无上下文消息")
        except Exception as e:
            self.ct.print_error(f"LLM调用失败: {e}")
            self.ct.print_info("消息已保存，可稍后重试")

    def _show_config(self) -> None:
        """显示当前配置信息。"""
        table = Table(self.theme)
        table.set_headers(["配置项", "值"])
        table.set_alignment(1, Table.ALIGN_LEFT)

        table.add_row(["默认提供商", self.config.get("default_provider", "N/A")])
        table.add_row(["默认模型", self.config.get_default_model()])
        table.add_row(["主题", self.config.get("theme.name", "default")])
        table.add_row(["数据目录", self.config.get_data_dir()])
        table.add_row(["最大上下文消息", str(self.config.get("chat.max_context_messages", 20))])
        table.add_row(["最大上下文Token", str(self.config.get("chat.max_context_tokens", 4000))])

        providers = self.config.list_providers()
        table.add_row(["可用提供商", ", ".join(providers)])

        print()
        table.print()
        print()

    def _list_sessions(self) -> None:
        """列出所有对话会话。"""
        sessions = self.chat_module.list_sessions(limit=10)
        if not sessions:
            self.ct.print_info("暂无会话")
            return

        table = Table(self.theme)
        table.set_headers(["ID", "标题", "消息数", "Token", "创建时间"])
        table.set_alignment(2, Table.ALIGN_RIGHT)
        table.set_alignment(3, Table.ALIGN_RIGHT)

        for session in sessions:
            sid = session.get("_id", "")
            short_id = sid[:12] + "..." if len(sid) > 12 else sid
            is_current = " *" if sid == self.chat_module.current_session_id else ""
            table.add_row([
                short_id + is_current,
                session.get("title", "N/A")[:30],
                str(session.get("message_count", 0)),
                str(session.get("total_tokens", 0)),
                session.get("_created_at", "N/A"),
            ])

        print()
        table.print()
        print()

    def _analyze_code(self, path: str) -> None:
        """分析代码目录或文件。

        Args:
            path: 文件或目录路径。
        """
        if os.path.isfile(path):
            result = self.code_module.analyze_file(path)
            table = Table(self.theme)
            table.set_headers(["属性", "值"])
            table.add_row(["文件", result.get("filename", "N/A")])
            table.add_row(["语言", result.get("language", "N/A")])
            table.add_row(["总行数", str(result.get("lines", 0))])
            table.add_row(["代码行", str(result.get("code_lines", 0))])
            table.add_row(["注释行", str(result.get("comment_lines", 0))])
            table.add_row(["空行", str(result.get("blank_lines", 0))])
            table.add_row(["字符数", str(result.get("characters", 0))])
            table.add_row(["文件大小", format_file_size(result.get("file_size", 0))])
            table.add_row(["复杂度", str(result.get("complexity", 0))])
            print()
            table.print()
            print()
        elif os.path.isdir(path):
            analysis = self.code_module.analyze_directory(path)
            report = self.code_module.format_report(analysis)
            print()
            print(report)
        else:
            self.ct.print_error(f"路径不存在: {path}")

    def _show_summary(self, filepath: str) -> None:
        """显示文档摘要。

        Args:
            filepath: 文件路径。
        """
        content = self._read_file_content(filepath)
        if content is None:
            return

        summary = self.doc_module.extract_summary(content)
        box = BorderedBox(self.theme, style="single")
        box.print(title="文档摘要", content=summary)

    def _show_keywords(self, filepath: str) -> None:
        """显示文档关键词。

        Args:
            filepath: 文件路径。
        """
        content = self._read_file_content(filepath)
        if content is None:
            return

        keywords = self.doc_module.extract_keywords(content)
        if not keywords:
            self.ct.print_info("未提取到关键词")
            return

        table = Table(self.theme)
        table.set_headers(["关键词", "权重"])
        table.set_alignment(1, Table.ALIGN_RIGHT)
        for word, weight in keywords:
            table.add_row([word, f"{weight:.4f}"])
        print()
        table.print()
        print()

    def _show_doc_stats(self, filepath: str) -> None:
        """显示文档统计信息。

        Args:
            filepath: 文件路径。
        """
        content = self._read_file_content(filepath)
        if content is None:
            return

        stats = self.doc_module.text_statistics(content)
        table = Table(self.theme)
        table.set_headers(["统计项", "值"])
        table.set_alignment(1, Table.ALIGN_RIGHT)
        for key, value in stats.items():
            label = {
                "characters": "字符数",
                "characters_no_spaces": "字符数(不含空格)",
                "words": "词数",
                "chinese_chars": "中文字符数",
                "sentences": "句子数",
                "paragraphs": "段落数",
                "lines": "行数",
                "non_empty_lines": "非空行数",
                "avg_word_length": "平均词长",
                "reading_time_minutes": "阅读时间(分钟)",
            }.get(key, key)
            table.add_row([label, str(value)])
        print()
        table.print()
        print()

    def _validate_doc(self, filepath: str) -> None:
        """验证文档格式。

        Args:
            filepath: 文件路径。
        """
        content = self._read_file_content(filepath)
        if content is None:
            return

        result = self.doc_module.validate_markdown(content)
        if result["is_valid"] and result["issue_count"] == 0:
            self.ct.print_success("Markdown格式验证通过")
        else:
            self.ct.print_warning(f"发现 {result['issue_count']} 个问题")
            for issue in result["issues"]:
                icon = {"error": "X", "warning": "!", "info": "i"}.get(
                    issue.get("type", "info"), "?"
                )
                print(f"  [{icon}] 行 {issue['line']}: {issue['message']}")

    def _read_file_content(self, filepath: str) -> Optional[str]:
        """读取文件内容并处理错误。

        Args:
            filepath: 文件路径。

        Returns:
            文件内容，失败返回None。
        """
        from nexusmind.core.utils import read_text_file
        content = read_text_file(filepath)
        if content is None:
            self.ct.print_error(f"无法读取文件: {filepath}")
        return content

    def _add_knowledge(self) -> None:
        """交互式添加知识条目。"""
        print()
        title = self.input_box.input("  标题: ")
        if not title.strip():
            self.ct.print_error("标题不能为空")
            return

        print(self.theme.muted("  输入内容（输入空行结束）:"))
        content_lines: List[str] = []
        while True:
            try:
                line = input("  > ")
                if not line.strip():
                    break
                content_lines.append(line)
            except (EOFError, KeyboardInterrupt):
                break

        content = "\n".join(content_lines)
        if not content.strip():
            self.ct.print_error("内容不能为空")
            return

        category = self.input_box.input("  分类 (可选): ")
        tags_str = self.input_box.input("  标签 (逗号分隔, 可选): ")
        tags = [t.strip() for t in tags_str.split(",") if t.strip()]

        entry = self.knowledge_module.create_entry(
            title=title.strip(),
            content=content,
            category=category.strip(),
            tags=tags,
        )

        if entry:
            self.ct.print_success(f"知识条目已创建 (ID: {entry.get('_id', 'N/A')})")
        else:
            self.ct.print_error("创建失败")

    def _list_knowledge(self) -> None:
        """列出知识条目。"""
        entries = self.knowledge_module.list_entries(limit=10)
        if not entries:
            self.ct.print_info("暂无知识条目")
            return

        table = Table(self.theme)
        table.set_headers(["ID", "标题", "分类", "标签", "创建时间"])
        for entry in entries:
            eid = entry.get("_id", "")
            short_id = eid[:12] + "..." if len(eid) > 12 else eid
            tags = ", ".join(entry.get("tags", [])[:3])
            table.add_row([
                short_id,
                entry.get("title", "N/A")[:25],
                entry.get("category", "")[:10],
                tags[:20],
                entry.get("_created_at", "N/A"),
            ])

        print()
        table.print()
        print()

    def _search_knowledge(self, query: str) -> None:
        """搜索知识条目。

        Args:
            query: 搜索查询。
        """
        results = self.knowledge_module.search(query)
        if not results:
            self.ct.print_info(f"未找到匹配 '{query}' 的条目")
            return

        self.ct.print_info(f"找到 {len(results)} 个结果:")
        for result in results:
            score = result.get("_relevance_score", 0)
            print(f"  {self.theme.primary(result.get('title', 'N/A'))} (相关度: {score})")
            summary = result.get("summary", "")
            if summary:
                print(f"    {self.theme.muted(summary[:80])}")

        print()

    def _list_tags(self) -> None:
        """列出所有标签。"""
        tags = self.knowledge_module.list_tags()
        if not tags:
            self.ct.print_info("暂无标签")
            return

        table = Table(self.theme)
        table.set_headers(["标签", "使用次数"])
        table.set_alignment(1, Table.ALIGN_RIGHT)
        for tag_info in tags[:20]:
            table.add_row([tag_info["tag"], str(tag_info["count"])])
        print()
        table.print()
        print()

    def _list_categories(self) -> None:
        """列出所有分类。"""
        categories = self.knowledge_module.list_categories()
        if not categories:
            self.ct.print_info("暂无分类")
            return

        table = Table(self.theme)
        table.set_headers(["分类", "条目数"])
        table.set_alignment(1, Table.ALIGN_RIGHT)
        for cat_info in categories:
            table.add_row([cat_info["category"], str(cat_info["count"])])
        print()
        table.print()
        print()

    def run(self) -> None:
        """运行仪表板主循环。"""
        Theme.clear_screen()
        self.show_banner()
        self.show_status()

        while self.running:
            try:
                command = self.input_box.input()
                if not command:
                    continue
                should_continue = self.handle_command(command)
                if not should_continue:
                    break
            except KeyboardInterrupt:
                print()
                self.ct.print_info("按 Ctrl+C 再次退出，或输入 quit")
                try:
                    command = self.input_box.input()
                    if command.strip().lower() in ("quit", "exit", ""):
                        break
                    self.handle_command(command)
                except KeyboardInterrupt:
                    print()
                    break

        self.ct.print_info("感谢使用 NexusMind，再见！")
        self.storage.flush()
