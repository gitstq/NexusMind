"""
CLI入口模块

使用argparse实现命令行解析，提供chat、code、doc、knowledge、
config、dashboard等子命令，支持全局选项和交互模式。
"""

import argparse
import os
import sys
from typing import Any, Dict, List, Optional

from nexusmind import __version__


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器。

    Returns:
        配置好的ArgumentParser实例。
    """
    parser = argparse.ArgumentParser(
        prog="nexusmind",
        description="NexusMind - 轻量级终端个人AI智能工作台",
        epilog="使用 'nexusmind <command> --help' 查看子命令帮助",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    global_group = parser.add_argument_group("全局选项")
    global_group.add_argument(
        "--config",
        type=str,
        default=None,
        help="自定义配置文件路径",
    )
    global_group.add_argument(
        "--verbose", "-V",
        action="store_true",
        default=False,
        help="详细输出模式",
    )
    global_group.add_argument(
        "--theme",
        type=str,
        default=None,
        choices=["default", "dark", "warm", "mono", "plain"],
        help="终端主题",
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    _add_dashboard_parser(subparsers)
    _add_chat_parser(subparsers)
    _add_code_parser(subparsers)
    _add_doc_parser(subparsers)
    _add_knowledge_parser(subparsers)
    _add_config_parser(subparsers)

    return parser


def _add_dashboard_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加dashboard子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    dashboard_parser = subparsers.add_parser(
        "dashboard",
        aliases=["dash"],
        help="启动交互式仪表板",
    )
    dashboard_parser.set_defaults(func=cmd_dashboard)


def _add_chat_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加chat子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    chat_parser = subparsers.add_parser(
        "chat",
        help="AI对话模块",
    )
    chat_parser.set_defaults(func=cmd_chat)

    chat_subparsers = chat_parser.add_subparsers(dest="chat_action")

    new_parser = chat_subparsers.add_parser("new", help="创建新会话")
    new_parser.add_argument("-t", "--title", type=str, default="", help="会话标题")
    new_parser.add_argument("-s", "--system-prompt", type=str, default="", help="系统提示词")
    new_parser.set_defaults(func=cmd_chat_new)

    list_parser = chat_subparsers.add_parser("list", help="列出所有会话")
    list_parser.add_argument("-n", "--limit", type=int, default=20, help="最大显示数量")
    list_parser.set_defaults(func=cmd_chat_list)

    switch_parser = chat_subparsers.add_parser("switch", help="切换会话")
    switch_parser.add_argument("session_id", type=str, help="会话ID")
    switch_parser.set_defaults(func=cmd_chat_switch)

    export_parser = chat_subparsers.add_parser("export", help="导出会话")
    export_parser.add_argument("-o", "--output", type=str, default="", help="输出文件路径")
    export_parser.add_argument("session_id", type=str, nargs="?", help="会话ID")
    export_parser.set_defaults(func=cmd_chat_export)

    delete_parser = chat_subparsers.add_parser("delete", help="删除会话")
    delete_parser.add_argument("session_id", type=str, help="会话ID")
    delete_parser.set_defaults(func=cmd_chat_delete)


def _add_code_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加code子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    code_parser = subparsers.add_parser(
        "code",
        help="代码分析模块",
    )
    code_parser.set_defaults(func=cmd_code)

    code_subparsers = code_parser.add_subparsers(dest="code_action")

    analyze_parser = code_subparsers.add_parser("analyze", help="分析代码")
    analyze_parser.add_argument("path", type=str, help="文件或目录路径")
    analyze_parser.add_argument("--no-recursive", action="store_true", help="不递归分析")
    analyze_parser.set_defaults(func=cmd_code_analyze)

    tree_parser = code_subparsers.add_parser("tree", help="显示目录树")
    tree_parser.add_argument("path", type=str, help="目录路径")
    tree_parser.add_argument("-d", "--depth", type=int, default=5, help="最大深度")
    tree_parser.set_defaults(func=cmd_code_tree)


def _add_doc_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加doc子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    doc_parser = subparsers.add_parser(
        "doc",
        help="文档处理模块",
    )
    doc_parser.set_defaults(func=cmd_doc)

    doc_subparsers = doc_parser.add_subparsers(dest="doc_action")

    summary_parser = doc_subparsers.add_parser("summary", help="提取文档摘要")
    summary_parser.add_argument("file", type=str, help="文件路径")
    summary_parser.add_argument("-n", "--sentences", type=int, default=5, help="最大句子数")
    summary_parser.set_defaults(func=cmd_doc_summary)

    keywords_parser = doc_subparsers.add_parser("keywords", help="提取关键词")
    keywords_parser.add_argument("file", type=str, help="文件路径")
    keywords_parser.add_argument("-n", "--count", type=int, default=10, help="关键词数量")
    keywords_parser.set_defaults(func=cmd_doc_keywords)

    stats_parser = doc_subparsers.add_parser("stats", help="文本统计")
    stats_parser.add_argument("file", type=str, help="文件路径")
    stats_parser.set_defaults(func=cmd_doc_stats)

    validate_parser = doc_subparsers.add_parser("validate", help="验证Markdown格式")
    validate_parser.add_argument("file", type=str, help="文件路径")
    validate_parser.add_argument("--fix", action="store_true", help="自动修复")
    validate_parser.set_defaults(func=cmd_doc_validate)


def _add_knowledge_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加knowledge子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    knowledge_parser = subparsers.add_parser(
        "knowledge",
        aliases=["kb"],
        help="知识管理模块",
    )
    knowledge_parser.set_defaults(func=cmd_knowledge)

    kb_subparsers = knowledge_parser.add_subparsers(dest="kb_action")

    add_parser = kb_subparsers.add_parser("add", help="添加知识条目")
    add_parser.add_argument("-t", "--title", type=str, required=True, help="标题")
    add_parser.add_argument("-c", "--content", type=str, required=True, help="内容")
    add_parser.add_argument("--category", type=str, default="", help="分类")
    add_parser.add_argument("--tags", type=str, default="", help="标签(逗号分隔)")
    add_parser.set_defaults(func=cmd_knowledge_add)

    list_parser = kb_subparsers.add_parser("list", help="列出知识条目")
    list_parser.add_argument("-n", "--limit", type=int, default=20, help="最大数量")
    list_parser.add_argument("--category", type=str, default="", help="按分类过滤")
    list_parser.add_argument("--tag", type=str, default="", help="按标签过滤")
    list_parser.set_defaults(func=cmd_knowledge_list)

    search_parser = kb_subparsers.add_parser("search", help="搜索知识条目")
    search_parser.add_argument("query", type=str, help="搜索查询")
    search_parser.add_argument("-n", "--limit", type=int, default=10, help="最大结果数")
    search_parser.set_defaults(func=cmd_knowledge_search)

    show_parser = kb_subparsers.add_parser("show", help="显示知识条目详情")
    show_parser.add_argument("entry_id", type=str, help="条目ID")
    show_parser.set_defaults(func=cmd_knowledge_show)

    delete_parser = kb_subparsers.add_parser("delete", help="删除知识条目")
    delete_parser.add_argument("entry_id", type=str, help="条目ID")
    delete_parser.set_defaults(func=cmd_knowledge_delete)

    tags_parser = kb_subparsers.add_parser("tags", help="列出所有标签")
    tags_parser.set_defaults(func=cmd_knowledge_tags)

    categories_parser = kb_subparsers.add_parser("categories", help="列出所有分类")
    categories_parser.set_defaults(func=cmd_knowledge_categories)

    export_parser = kb_subparsers.add_parser("export", help="导出知识库")
    export_parser.add_argument("-o", "--output", type=str, required=True, help="输出文件")
    export_parser.add_argument("-f", "--format", type=str, default="json", choices=["json", "markdown"], help="导出格式")
    export_parser.set_defaults(func=cmd_knowledge_export)

    import_parser = kb_subparsers.add_parser("import", help="导入知识库")
    import_parser.add_argument("file", type=str, help="输入文件")
    import_parser.add_argument("-f", "--format", type=str, default="json", choices=["json", "markdown"], help="导入格式")
    import_parser.set_defaults(func=cmd_knowledge_import)


def _add_config_parser(
    subparsers: argparse._SubParsersAction,
) -> None:
    """添加config子命令解析器。

    Args:
        subparsers: 子命令解析器组。
    """
    config_parser = subparsers.add_parser(
        "config",
        help="配置管理",
    )
    config_parser.set_defaults(func=cmd_config)

    config_subparsers = config_parser.add_subparsers(dest="config_action")

    show_parser = config_subparsers.add_parser("show", help="显示当前配置")
    show_parser.set_defaults(func=cmd_config_show)

    set_parser = config_subparsers.add_parser("set", help="设置配置项")
    set_parser.add_argument("key", type=str, help="配置键（如 default_provider）")
    set_parser.add_argument("value", type=str, help="配置值")
    set_parser.set_defaults(func=cmd_config_set)

    providers_parser = config_subparsers.add_parser("providers", help="列出可用提供商")
    providers_parser.set_defaults(func=cmd_config_providers)

    reset_parser = config_subparsers.add_parser("reset", help="重置为默认配置")
    reset_parser.add_argument("--confirm", action="store_true", help="确认重置")
    reset_parser.set_defaults(func=cmd_config_reset)


def _get_config(args: argparse.Namespace) -> "Config":
    """从命令行参数创建配置管理器。

    Args:
        args: 命令行参数。

    Returns:
        配置管理器实例。
    """
    from nexusmind.core.config import Config
    config_dir = getattr(args, "config", None)
    config = Config(config_dir)

    theme = getattr(args, "theme", None)
    if theme:
        config.set("theme.name", theme)

    return config


def _get_storage(config: "Config") -> "Storage":
    """从配置创建存储引擎。

    Args:
        config: 配置管理器。

    Returns:
        存储引擎实例。
    """
    from nexusmind.core.storage import Storage
    return Storage(
        config.get_data_dir(),
        backup_count=config.get("storage.backup_count", 5),
        auto_backup=config.get("storage.auto_backup", True),
    )


# ============ Dashboard 命令 ============

def cmd_dashboard(args: argparse.Namespace) -> int:
    """启动交互式仪表板。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.dashboard import Dashboard

    config = _get_config(args)
    dashboard = Dashboard(config)
    dashboard.run()
    return 0


# ============ Chat 命令 ============

def cmd_chat(args: argparse.Namespace) -> int:
    """进入对话交互模式。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.dashboard import Dashboard

    config = _get_config(args)
    dashboard = Dashboard(config)
    dashboard.current_module = "chat"
    dashboard.show_banner()
    dashboard.show_status()
    dashboard.run()
    return 0


def cmd_chat_new(args: argparse.Namespace) -> int:
    """创建新对话会话。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.chat import ChatModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    chat = ChatModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    session = chat.create_session(
        title=args.title,
        system_prompt=args.system_prompt,
    )
    print(theme.success(f"会话已创建: {session.get('title', 'N/A')}"))
    print(theme.info(f"会话ID: {session.get('_id', 'N/A')}"))
    storage.flush()
    return 0


def cmd_chat_list(args: argparse.Namespace) -> int:
    """列出所有对话会话。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.chat import ChatModule
    from nexusmind.ui.theme import Theme
    from nexusmind.ui.widgets import Table

    config = _get_config(args)
    storage = _get_storage(config)
    chat = ChatModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    sessions = chat.list_sessions(limit=args.limit)
    if not sessions:
        print(theme.info("暂无会话"))
        return 0

    table = Table(theme)
    table.set_headers(["ID", "标题", "消息数", "Token", "创建时间"])
    for session in sessions:
        sid = session.get("_id", "")
        table.add_row([
            sid[:16],
            session.get("title", "N/A")[:30],
            str(session.get("message_count", 0)),
            str(session.get("total_tokens", 0)),
            session.get("_created_at", "N/A"),
        ])
    table.print()
    return 0


def cmd_chat_switch(args: argparse.Namespace) -> int:
    """切换对话会话。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.chat import ChatModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    chat = ChatModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    if chat.switch_session(args.session_id):
        session = chat.get_session()
        print(theme.success(f"已切换到会话: {session.get('title', 'N/A') if session else 'N/A'}"))
        return 0
    else:
        print(theme.error("会话不存在"))
        return 1


def cmd_chat_export(args: argparse.Namespace) -> int:
    """导出对话会话。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.chat import ChatModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    chat = ChatModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    session_id = args.session_id or chat.current_session_id
    path = chat.export_session(session_id=session_id, output_path=args.output)
    if path:
        print(theme.success(f"会话已导出到: {path}"))
        return 0
    else:
        print(theme.error("导出失败"))
        return 1


def cmd_chat_delete(args: argparse.Namespace) -> int:
    """删除对话会话。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.chat import ChatModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    chat = ChatModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    if chat.delete_session(args.session_id):
        print(theme.success("会话已删除"))
        return 0
    else:
        print(theme.error("会话不存在"))
        return 1


# ============ Code 命令 ============

def cmd_code(args: argparse.Namespace) -> int:
    """显示代码分析帮助。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    print("使用 'nexusmind code analyze <path>' 或 'nexusmind code tree <path>'")
    return 0


def cmd_code_analyze(args: argparse.Namespace) -> int:
    """分析代码文件或目录。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.code import CodeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))
    code = CodeModule(config)

    if os.path.isfile(args.path):
        result = code.analyze_file(args.path)
        if result.get("error"):
            print(theme.error(result["error"]))
            return 1
        print(f"文件: {result.get('filename', 'N/A')}")
        print(f"语言: {result.get('language', 'N/A')}")
        print(f"行数: {result.get('lines', 0)}")
        print(f"代码行: {result.get('code_lines', 0)}")
        print(f"注释行: {result.get('comment_lines', 0)}")
        print(f"空行: {result.get('blank_lines', 0)}")
        print(f"复杂度: {result.get('complexity', 0)}")
        return 0
    elif os.path.isdir(args.path):
        analysis = code.analyze_directory(args.path, recursive=not args.no_recursive)
        report = code.format_report(analysis)
        print(report)
        return 0
    else:
        print(theme.error(f"路径不存在: {args.path}"))
        return 1


def cmd_code_tree(args: argparse.Namespace) -> int:
    """显示目录结构树。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.code import CodeModule

    config = _get_config(args)
    code = CodeModule(config)
    tree = code.generate_tree(args.path, max_depth=args.depth)
    print(tree)
    return 0


# ============ Doc 命令 ============

def cmd_doc(args: argparse.Namespace) -> int:
    """显示文档处理帮助。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    print("使用 'nexusmind doc summary/keywords/stats/validate <file>'")
    return 0


def cmd_doc_summary(args: argparse.Namespace) -> int:
    """提取文档摘要。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.core.utils import read_text_file
    from nexusmind.modules.doc import DocModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))
    doc = DocModule(config)

    content = read_text_file(args.file)
    if content is None:
        print(theme.error(f"无法读取文件: {args.file}"))
        return 1

    summary = doc.extract_summary(content, max_sentences=args.sentences)
    print(summary)
    return 0


def cmd_doc_keywords(args: argparse.Namespace) -> int:
    """提取文档关键词。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.core.utils import read_text_file
    from nexusmind.modules.doc import DocModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))
    doc = DocModule(config)

    content = read_text_file(args.file)
    if content is None:
        print(theme.error(f"无法读取文件: {args.file}"))
        return 1

    keywords = doc.extract_keywords(content, count=args.count)
    for word, weight in keywords:
        bar = "#" * int(weight * 500)
        print(f"  {word:<20} {bar}")
    return 0


def cmd_doc_stats(args: argparse.Namespace) -> int:
    """显示文档统计信息。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.core.utils import read_text_file
    from nexusmind.modules.doc import DocModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))
    doc = DocModule(config)

    content = read_text_file(args.file)
    if content is None:
        print(theme.error(f"无法读取文件: {args.file}"))
        return 1

    stats = doc.text_statistics(content)
    for key, value in stats.items():
        label_map = {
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
        }
        label = label_map.get(key, key)
        print(f"  {label}: {value}")
    return 0


def cmd_doc_validate(args: argparse.Namespace) -> int:
    """验证Markdown格式。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.core.utils import read_text_file, write_text_file
    from nexusmind.modules.doc import DocModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))
    doc = DocModule(config)

    content = read_text_file(args.file)
    if content is None:
        print(theme.error(f"无法读取文件: {args.file}"))
        return 1

    result = doc.validate_markdown(content)
    if result["issue_count"] == 0:
        print(theme.success("Markdown格式验证通过"))
        return 0
    else:
        for issue in result["issues"]:
            icon = {"error": "X", "warning": "!", "info": "i"}.get(
                issue.get("type", "info"), "?"
            )
            print(f"  [{icon}] 行 {issue['line']}: {issue['message']}")

        if args.fix:
            fixed_path = args.file
            if write_text_file(fixed_path, result["fixed_text"]):
                print(theme.success(f"已修复并保存到: {fixed_path}"))
            else:
                print(theme.error("保存修复结果失败"))

        return 1


# ============ Knowledge 命令 ============

def cmd_knowledge(args: argparse.Namespace) -> int:
    """进入知识管理交互模式。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.dashboard import Dashboard

    config = _get_config(args)
    dashboard = Dashboard(config)
    dashboard.current_module = "knowledge"
    dashboard.show_banner()
    dashboard.show_status()
    dashboard.run()
    return 0


def cmd_knowledge_add(args: argparse.Namespace) -> int:
    """添加知识条目。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []

    entry = kb.create_entry(
        title=args.title,
        content=args.content,
        category=args.category,
        tags=tags,
    )

    if entry:
        print(theme.success(f"知识条目已创建 (ID: {entry.get('_id', 'N/A')})"))
        storage.flush()
        return 0
    else:
        print(theme.error("创建失败"))
        return 1


def cmd_knowledge_list(args: argparse.Namespace) -> int:
    """列出知识条目。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme
    from nexusmind.ui.widgets import Table

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    entries = kb.list_entries(
        category=args.category,
        tag=args.tag,
        limit=args.limit,
    )

    if not entries:
        print(theme.info("暂无知识条目"))
        return 0

    table = Table(theme)
    table.set_headers(["ID", "标题", "分类", "标签", "创建时间"])
    for entry in entries:
        eid = entry.get("_id", "")
        tags = ", ".join(entry.get("tags", [])[:3])
        table.add_row([
            eid[:16],
            entry.get("title", "N/A")[:25],
            entry.get("category", "")[:10],
            tags[:20],
            entry.get("_created_at", "N/A"),
        ])
    table.print()
    return 0


def cmd_knowledge_search(args: argparse.Namespace) -> int:
    """搜索知识条目。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    results = kb.search(args.query, limit=args.limit)
    if not results:
        print(theme.info(f"未找到匹配 '{args.query}' 的条目"))
        return 0

    print(theme.info(f"找到 {len(results)} 个结果:"))
    for result in results:
        score = result.get("_relevance_score", 0)
        print(f"  {theme.primary(result.get('title', 'N/A'))} (相关度: {score})")
        summary = result.get("summary", "")
        if summary:
            print(f"    {summary[:80]}")
    return 0


def cmd_knowledge_show(args: argparse.Namespace) -> int:
    """显示知识条目详情。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    entry = kb.read_entry(args.entry_id)
    if entry is None:
        print(theme.error("条目不存在"))
        return 1

    print(theme.bold(theme.primary(f"标题: {entry.get('title', 'N/A')}")))
    print(f"ID: {entry.get('_id', 'N/A')}")
    print(f"分类: {entry.get('category', 'N/A')}")
    print(f"标签: {', '.join(entry.get('tags', []))}")
    print(f"创建: {entry.get('_created_at', 'N/A')}")
    print(f"更新: {entry.get('_updated_at', 'N/A')}")
    print()
    print(entry.get("content", ""))
    return 0


def cmd_knowledge_delete(args: argparse.Namespace) -> int:
    """删除知识条目。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    if kb.delete_entry(args.entry_id):
        print(theme.success("条目已删除"))
        storage.flush()
        return 0
    else:
        print(theme.error("条目不存在"))
        return 1


def cmd_knowledge_tags(args: argparse.Namespace) -> int:
    """列出所有标签。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme
    from nexusmind.ui.widgets import Table

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    tags = kb.list_tags()
    if not tags:
        print(theme.info("暂无标签"))
        return 0

    table = Table(theme)
    table.set_headers(["标签", "使用次数"])
    for tag_info in tags:
        table.add_row([tag_info["tag"], str(tag_info["count"])])
    table.print()
    return 0


def cmd_knowledge_categories(args: argparse.Namespace) -> int:
    """列出所有分类。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme
    from nexusmind.ui.widgets import Table

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    categories = kb.list_categories()
    if not categories:
        print(theme.info("暂无分类"))
        return 0

    table = Table(theme)
    table.set_headers(["分类", "条目数"])
    for cat_info in categories:
        table.add_row([cat_info["category"], str(cat_info["count"])])
    table.print()
    return 0


def cmd_knowledge_export(args: argparse.Namespace) -> int:
    """导出知识库。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    if kb.export_entries(args.output, format_type=args.format):
        print(theme.success(f"知识库已导出到: {args.output}"))
        return 0
    else:
        print(theme.error("导出失败"))
        return 1


def cmd_knowledge_import(args: argparse.Namespace) -> int:
    """导入知识库。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.modules.knowledge import KnowledgeModule
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    storage = _get_storage(config)
    kb = KnowledgeModule(config, storage)
    theme = Theme(config.get("theme.name", "default"))

    imported, errors = kb.import_entries(args.file, format_type=args.format)
    print(theme.success(f"成功导入 {imported} 个条目"))
    if errors:
        for err in errors[:5]:
            print(theme.warning(err))
    storage.flush()
    return 0


# ============ Config 命令 ============

def cmd_config(args: argparse.Namespace) -> int:
    """显示配置帮助。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    print("使用 'nexusmind config show/set/providers/reset'")
    return 0


def cmd_config_show(args: argparse.Namespace) -> int:
    """显示当前配置。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    import json
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))

    config_dict = config.to_dict()
    api_keys_removed = _remove_api_keys(config_dict)
    print(json.dumps(api_keys_removed, indent=2, ensure_ascii=False))
    return 0


def cmd_config_set(args: argparse.Namespace) -> int:
    """设置配置项。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))

    if config.set(args.key, args.value):
        print(theme.success(f"已设置 {args.key} = {args.value}"))
        return 0
    else:
        print(theme.error("设置失败"))
        return 1


def cmd_config_providers(args: argparse.Namespace) -> int:
    """列出可用提供商。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.theme import Theme
    from nexusmind.ui.widgets import Table

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))

    providers = config.list_providers()
    table = Table(theme)
    table.set_headers(["提供商", "默认模型", "API密钥状态", "Base URL"])

    for provider in providers:
        models = config.list_models(provider)
        default_model = config.get_default_model(provider)
        api_key = config.get_api_key(provider)
        key_status = "已配置" if api_key else "未配置"
        base_url = config.get_base_url(provider)
        table.add_row([
            provider,
            default_model,
            key_status,
            base_url,
        ])

    table.print()
    return 0


def cmd_config_reset(args: argparse.Namespace) -> int:
    """重置配置为默认值。

    Args:
        args: 命令行参数。

    Returns:
        退出码。
    """
    from nexusmind.ui.theme import Theme

    config = _get_config(args)
    theme = Theme(config.get("theme.name", "default"))

    if not args.confirm:
        print(theme.warning("此操作将重置所有配置为默认值，使用 --confirm 确认"))
        return 1

    if config.reset():
        print(theme.success("配置已重置为默认值"))
        return 0
    else:
        print(theme.error("重置失败"))
        return 1


def _remove_api_keys(obj: Any) -> Any:
    """递归移除配置字典中的API密钥。

    Args:
        obj: 配置对象。

    Returns:
        移除API密钥后的配置对象。
    """
    if isinstance(obj, dict):
        result = {}
        for key, value in obj.items():
            if "api_key" in key.lower() and key != "api_key_env":
                result[key] = "***" if value else ""
            else:
                result[key] = _remove_api_keys(value)
        return result
    elif isinstance(obj, list):
        return [_remove_api_keys(item) for item in obj]
    return obj


def main(argv: Optional[List[str]] = None) -> int:
    """CLI主入口函数。

    Args:
        argv: 命令行参数列表。为None时使用sys.argv。

    Returns:
        退出码。
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    func = getattr(args, "func", None)
    if func is None:
        parser.parse_args([args.command, "--help"])
        return 0

    try:
        return func(args)
    except KeyboardInterrupt:
        print("\n操作已取消")
        return 130
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        if getattr(args, "verbose", False):
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
