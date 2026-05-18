"""
UI组件模块

提供终端UI组件，包括彩色文本、表格、进度条、输入框、
边框容器和状态行。
"""

import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from nexusmind.ui.theme import Theme


class ColoredText:
    """彩色文本输出组件。

    提供便捷的彩色文本输出方法。

    Attributes:
        theme: 主题实例。
    """

    def __init__(self, theme: Optional[Theme] = None) -> None:
        """初始化彩色文本组件。

        Args:
            theme: 主题实例。为None时使用默认主题。
        """
        self.theme = theme or Theme()

    def print(self, text: str, color: Optional[str] = None, **kwargs: Any) -> None:
        """输出彩色文本。

        Args:
            text: 文本内容。
            color: 颜色名称。
            **kwargs: 传递给print的额外参数。
        """
        if color:
            output = self.theme.colorize(text, color)
        else:
            output = text
        print(output, **kwargs)

    def print_success(self, text: str) -> None:
        """输出成功信息。

        Args:
            text: 信息文本。
        """
        print(self.theme.success(f"  [OK] {text}"))

    def print_error(self, text: str) -> None:
        """输出错误信息。

        Args:
            text: 信息文本。
        """
        print(self.theme.error(f"  [ERROR] {text}"))

    def print_warning(self, text: str) -> None:
        """输出警告信息。

        Args:
            text: 信息文本。
        """
        print(self.theme.warning(f"  [WARN] {text}"))

    def print_info(self, text: str) -> None:
        """输出信息提示。

        Args:
            text: 信息文本。
        """
        print(self.theme.info(f"  [INFO] {text}"))

    def print_title(self, text: str) -> None:
        """输出标题。

        Args:
            text: 标题文本。
        """
        width = Theme.get_terminal_size()[0]
        print()
        print(self.theme.bold(self.theme.primary(text)))
        print(self.theme.primary("-" * min(len(text), width)))
        print()

    def print_key_value(self, key: str, value: str) -> None:
        """输出键值对。

        Args:
            key: 键名。
            value: 值。
        """
        print(f"  {self.theme.secondary(key + ':'):<20} {value}")


class Table:
    """终端表格组件。

    支持自动列宽计算、对齐方式和边框样式。

    Attributes:
        headers: 表头列表。
        rows: 数据行列表。
        theme: 主题实例。
    """

    ALIGN_LEFT = "left"
    ALIGN_RIGHT = "right"
    ALIGN_CENTER = "center"

    def __init__(
        self,
        headers: Optional[List[str]] = None,
        theme: Optional[Theme] = None,
    ) -> None:
        """初始化表格组件。

        Args:
            headers: 表头列表。
            theme: 主题实例。
        """
        self.headers: List[str] = headers or []
        self.rows: List[List[str]] = []
        self.alignments: List[str] = []
        self.theme = theme or Theme()
        self.max_width: int = 80
        self.show_borders: bool = True

    def set_headers(self, headers: List[str]) -> "Table":
        """设置表头。

        Args:
            headers: 表头列表。

        Returns:
            自身实例，支持链式调用。
        """
        self.headers = headers
        self.alignments = [self.ALIGN_LEFT] * len(headers)
        return self

    def set_alignment(self, column: int, align: str) -> "Table":
        """设置列对齐方式。

        Args:
            column: 列索引（从0开始）。
            align: 对齐方式（left/right/center）。

        Returns:
            自身实例。
        """
        if 0 <= column < len(self.alignments):
            self.alignments[column] = align
        return self

    def add_row(self, row: List[str]) -> "Table":
        """添加数据行。

        Args:
            row: 行数据列表。

        Returns:
            自身实例。
        """
        self.rows.append(row)
        return self

    def add_rows(self, rows: List[List[str]]) -> "Table":
        """批量添加数据行。

        Args:
            rows: 行数据列表。

        Returns:
            自身实例。
        """
        self.rows.extend(rows)
        return self

    def _calculate_column_widths(self) -> List[int]:
        """计算各列宽度。

        Returns:
            列宽度列表。
        """
        if not self.headers and not self.rows:
            return []

        num_cols = max(
            len(self.headers),
            max((len(row) for row in self.rows), default=0),
        )

        widths = [0] * num_cols
        for i, header in enumerate(self.headers):
            widths[i] = max(widths[i], len(str(header)))

        for row in self.rows:
            for i, cell in enumerate(row):
                if i < len(widths):
                    widths[i] = max(widths[i], len(str(cell)))

        total_width = sum(widths) + len(widths) + 1
        terminal_width = Theme.get_terminal_size()[0]

        if total_width > terminal_width - 4:
            available = terminal_width - 4 - len(widths) - 1
            if available > 0:
                max_col = max(widths) if widths else 0
                if max_col > 0:
                    ratio = available / sum(widths) if sum(widths) > 0 else 1
                    widths = [max(3, int(w * ratio)) for w in widths]

        return widths

    def _align_text(self, text: str, width: int, align: str) -> str:
        """对齐文本到指定宽度。

        Args:
            text: 文本。
            width: 目标宽度。
            align: 对齐方式。

        Returns:
            对齐后的文本。
        """
        text = str(text)
        if len(text) > width:
            return text[: width - 3] + "..."

        if align == self.ALIGN_RIGHT:
            return text.rjust(width)
        elif align == self.ALIGN_CENTER:
            return text.center(width)
        return text.ljust(width)

    def render(self) -> str:
        """渲染表格为字符串。

        Returns:
            表格字符串。
        """
        if not self.headers and not self.rows:
            return ""

        widths = self._calculate_column_widths()
        lines: List[str] = []

        if self.show_borders:
            separator = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
        else:
            separator = ""

        if self.headers:
            if separator:
                lines.append(separator)
            header_line = "|"
            for i, header in enumerate(self.headers):
                w = widths[i] if i < len(widths) else 10
                a = self.alignments[i] if i < len(self.alignments) else self.ALIGN_LEFT
                header_line += f" {self._align_text(header, w, a)} |"
            lines.append(header_line)
            if separator:
                lines.append(separator)

        for row in self.rows:
            row_line = "|"
            for i, cell in enumerate(row):
                w = widths[i] if i < len(widths) else 10
                a = self.alignments[i] if i < len(self.alignments) else self.ALIGN_LEFT
                row_line += f" {self._align_text(str(cell), w, a)} |"
            lines.append(row_line)

        if separator and self.rows:
            lines.append(separator)

        return "\n".join(lines)

    def print(self) -> None:
        """打印表格到终端。"""
        output = self.render()
        if output:
            print(output)

    def clear(self) -> None:
        """清空表格数据。"""
        self.rows = []


class ProgressBar:
    """终端进度条组件。

    显示任务进度，支持百分比、速度估算和自定义样式。

    Attributes:
        theme: 主题实例。
    """

    def __init__(
        self,
        total: int,
        theme: Optional[Theme] = None,
        width: int = 40,
        prefix: str = "",
    ) -> None:
        """初始化进度条。

        Args:
            total: 总任务数量。
            theme: 主题实例。
            width: 进度条宽度（字符数）。
            prefix: 前缀文本。
        """
        self.total = total
        self.current = 0
        self.theme = theme or Theme()
        self.width = width
        self.prefix = prefix
        self.start_time: Optional[float] = None
        self._last_print_len = 0

    def update(self, current: int) -> None:
        """更新进度条。

        Args:
            current: 当前进度值。
        """
        if self.start_time is None:
            self.start_time = time.time()

        self.current = min(current, self.total)
        self._render_progress()

    def _render_progress(self) -> None:
        """渲染进度条到终端。"""
        if self.total <= 0:
            return

        percent = self.current / self.total
        filled = int(self.width * percent)
        empty = self.width - filled

        bar = self.theme.primary("#" * filled) + self.theme.muted("-" * empty)

        elapsed = time.time() - (self.start_time or time.time())
        speed = self.current / elapsed if elapsed > 0 else 0

        if speed > 0 and self.current < self.total:
            remaining = (self.total - self.current) / speed
            eta = f"ETA: {int(remaining)}s"
        else:
            eta = ""

        line = f"\r  {self.prefix} {bar} {percent:>6.1%}"
        if eta:
            line += f"  {eta}"
        line += "    "

        sys.stdout.write(line)
        sys.stdout.flush()
        self._last_print_len = len(line)

    def finish(self) -> None:
        """完成进度条，换行。"""
        self.update(self.total)
        print()
        self.start_time = None

    def __enter__(self) -> "ProgressBar":
        """进入上下文管理器。"""
        return self

    def __exit__(self, *args: Any) -> None:
        """退出上下文管理器，完成进度条。"""
        self.finish()


class InputBox:
    """终端输入框组件。

    支持命令历史记录和行编辑。

    Attributes:
        theme: 主题实例。
        prompt: 提示符。
    """

    def __init__(
        self,
        prompt: str = "> ",
        theme: Optional[Theme] = None,
        history_size: int = 100,
    ) -> None:
        """初始化输入框。

        Args:
            prompt: 提示符。
            theme: 主题实例。
            history_size: 历史记录最大数量。
        """
        self.theme = theme or Theme()
        self.prompt = prompt
        self.history: List[str] = []
        self.history_index: int = -1
        self.history_size = history_size

    def input(self, prompt: Optional[str] = None) -> str:
        """获取用户输入。

        Args:
            prompt: 自定义提示符。为None时使用默认提示符。

        Returns:
            用户输入的字符串。
        """
        actual_prompt = prompt or self.prompt
        try:
            user_input = input(self.theme.primary(actual_prompt))
        except (EOFError, KeyboardInterrupt):
            print()
            return ""

        if user_input.strip():
            self._add_history(user_input.strip())

        return user_input

    def _add_history(self, command: str) -> None:
        """添加命令到历史记录。

        Args:
            command: 命令字符串。
        """
        if self.history and self.history[-1] == command:
            return

        self.history.append(command)
        if len(self.history) > self.history_size:
            self.history = self.history[-self.history_size :]

        self.history_index = len(self.history)

    def get_history(self, limit: int = 20) -> List[str]:
        """获取命令历史记录。

        Args:
            limit: 最大返回数量。

        Returns:
            历史命令列表。
        """
        return self.history[-limit:]

    def clear_history(self) -> None:
        """清空命令历史记录。"""
        self.history = []
        self.history_index = -1


class BorderedBox:
    """边框容器组件。

    用边框包裹文本内容，支持多种边框样式。

    Attributes:
        theme: 主题实例。
    """

    STYLES: Dict[str, Dict[str, str]] = {
        "single": {
            "tl": "+", "tr": "+", "bl": "+", "br": "+",
            "h": "-", "v": "|",
        },
        "double": {
            "tl": "#", "tr": "#", "bl": "#", "br": "#",
            "h": "=", "v": "|",
        },
        "round": {
            "tl": ".", "tr": ".", "bl": "'", "br": "'",
            "h": "-", "v": "|",
        },
        "bold": {
            "tl": "+", "tr": "+", "bl": "+", "br": "+",
            "h": "=", "v": "|",
        },
    }

    def __init__(
        self,
        theme: Optional[Theme] = None,
        style: str = "single",
        padding: int = 1,
    ) -> None:
        """初始化边框容器。

        Args:
            theme: 主题实例。
            style: 边框样式名称。
            padding: 内边距。
        """
        self.theme = theme or Theme()
        self.style = style
        self.padding = padding

    def render(
        self,
        title: str = "",
        content: str = "",
        width: int = 0,
    ) -> str:
        """渲染边框容器。

        Args:
            title: 标题文本。
            content: 内容文本。
            width: 容器宽度。为0时自动计算。

        Returns:
            渲染后的字符串。
        """
        chars = self.STYLES.get(self.style, self.STYLES["single"])

        lines = content.split("\n") if content else []
        content_width = max((len(line) for line in lines), default=0)

        if width <= 0:
            width = max(content_width + self.padding * 2 + 2, 40)

        if title:
            width = max(width, len(title) + 6)

        inner_width = width - 2

        output: List[str] = []

        if title:
            title_line = (
                f"{chars['tl']}{chars['h']}"
                f" {title} "
                f"{chars['h'] * max(1, inner_width - len(title) - 2)}"
                f"{chars['tr']}"
            )
        else:
            title_line = f"{chars['tl']}{chars['h'] * inner_width}{chars['tr']}"
        output.append(self.theme.muted(title_line))

        for _ in range(self.padding):
            output.append(
                self.theme.muted(f"{chars['v']}{' ' * inner_width}{chars['v']}")
            )

        for line in lines:
            padded = " " * self.padding + line + " " * self.padding
            padded = padded[:inner_width].ljust(inner_width)
            output.append(
                f"{self.theme.muted(chars['v'])}{padded}{self.theme.muted(chars['v'])}"
            )

        for _ in range(self.padding):
            output.append(
                self.theme.muted(f"{chars['v']}{' ' * inner_width}{chars['v']}")
            )

        bottom_line = f"{chars['bl']}{chars['h'] * inner_width}{chars['br']}"
        output.append(self.theme.muted(bottom_line))

        return "\n".join(output)

    def print(
        self,
        title: str = "",
        content: str = "",
        width: int = 0,
    ) -> None:
        """打印边框容器到终端。

        Args:
            title: 标题。
            content: 内容。
            width: 宽度。
        """
        print(self.render(title, content, width))


class StatusLine:
    """状态行组件。

    在终端底部显示状态信息。

    Attributes:
        theme: 主题实例。
    """

    def __init__(self, theme: Optional[Theme] = None) -> None:
        """初始化状态行组件。

        Args:
            theme: 主题实例。
        """
        self.theme = theme or Theme()
        self._sections: List[Tuple[str, str]] = []

    def add(self, text: str, color: Optional[str] = None) -> "StatusLine":
        """添加状态区段。

        Args:
            text: 状态文本。
            color: 文本颜色。

        Returns:
            自身实例。
        """
        self._sections.append((text, color))
        return self

    def clear(self) -> "StatusLine":
        """清空状态区段。

        Returns:
            自身实例。
        """
        self._sections = []
        return self

    def render(self) -> str:
        """渲染状态行。

        Returns:
            状态行字符串。
        """
        terminal_width = Theme.get_terminal_size()[0]
        parts: List[str] = []

        for text, color in self._sections:
            if color:
                parts.append(self.theme.colorize(text, color))
            else:
                parts.append(text)

        separator = self.theme.muted(" | ")
        line = separator.join(parts)

        if len(line) > terminal_width:
            line = line[: terminal_width - 3] + "..."

        return self.theme.muted(f"[{line}]")

    def print(self) -> None:
        """打印状态行到终端。"""
        print(self.render())
