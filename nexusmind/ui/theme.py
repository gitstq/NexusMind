"""
终端主题与颜色模块

提供终端颜色定义和主题管理，支持多种预设主题。
"""

import os
import sys
from typing import Dict, Optional, Tuple


class Theme:
    """终端主题管理类。

    提供终端颜色输出功能，支持多种预设主题和自定义颜色。

    Attributes:
        name: 主题名称。
        colors: 颜色代码映射字典。
        supports_color: 终端是否支持颜色输出。
    """

    # ANSI颜色代码
    COLOR_CODES: Dict[str, str] = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "bright_black": "\033[90m",
        "bright_red": "\033[91m",
        "bright_green": "\033[92m",
        "bright_yellow": "\033[93m",
        "bright_blue": "\033[94m",
        "bright_magenta": "\033[95m",
        "bright_cyan": "\033[96m",
        "bright_white": "\033[97m",
        "default": "\033[39m",
    }

    # ANSI样式代码
    STYLE_CODES: Dict[str, str] = {
        "reset": "\033[0m",
        "bold": "\033[1m",
        "dim": "\033[2m",
        "italic": "\033[3m",
        "underline": "\033[4m",
        "blink": "\033[5m",
        "reverse": "\033[7m",
    }

    # 背景色代码
    BG_CODES: Dict[str, str] = {
        "black": "\033[40m",
        "red": "\033[41m",
        "green": "\033[42m",
        "yellow": "\033[43m",
        "blue": "\033[44m",
        "magenta": "\033[45m",
        "cyan": "\033[46m",
        "white": "\033[47m",
        "bright_black": "\033[100m",
        "bright_red": "\033[101m",
        "bright_green": "\033[102m",
        "bright_yellow": "\033[103m",
        "bright_blue": "\033[104m",
        "bright_magenta": "\033[105m",
        "bright_cyan": "\033[106m",
        "bright_white": "\033[107m",
    }

    # 预设主题
    PRESETS: Dict[str, Dict[str, str]] = {
        "default": {
            "primary": "cyan",
            "secondary": "blue",
            "success": "green",
            "warning": "yellow",
            "error": "red",
            "info": "white",
            "muted": "bright_black",
        },
        "dark": {
            "primary": "bright_cyan",
            "secondary": "bright_blue",
            "success": "bright_green",
            "warning": "bright_yellow",
            "error": "bright_red",
            "info": "bright_white",
            "muted": "bright_black",
        },
        "warm": {
            "primary": "yellow",
            "secondary": "magenta",
            "success": "green",
            "warning": "red",
            "error": "bright_red",
            "info": "white",
            "muted": "bright_black",
        },
        "mono": {
            "primary": "white",
            "secondary": "bright_white",
            "success": "white",
            "warning": "white",
            "error": "white",
            "info": "white",
            "muted": "bright_black",
        },
    }

    def __init__(self, name: str = "default") -> None:
        """初始化主题。

        Args:
            name: 主题名称（预设主题名或 'plain' 禁用颜色）。
        """
        self.name = name
        self.supports_color = self._detect_color_support()
        self.colors: Dict[str, str] = {}

        if name == "plain" or not self.supports_color:
            self.colors = {k: "" for k in self.PRESETS.get("default", {})}
        else:
            preset = self.PRESETS.get(name, self.PRESETS["default"])
            self.colors = {
                k: self.COLOR_CODES.get(v, "")
                for k, v in preset.items()
            }

    def _detect_color_support(self) -> bool:
        """检测终端是否支持颜色输出。

        Returns:
            支持颜色返回True，否则返回False。
        """
        if os.environ.get("NO_COLOR"):
            return False

        if os.environ.get("TERM") in ("dumb", "unknown"):
            return False

        if sys.platform == "win32":
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                handle = kernel32.GetStdHandle(-11)
                mode = ctypes.c_ulong()
                kernel32.GetConsoleMode(handle, ctypes.byref(mode))
                kernel32.SetConsoleMode(
                    handle, mode.value | 0x0004
                )
                return True
            except Exception:
                return os.environ.get("ANSICON") is not None or "256color" in os.environ.get("TERM", "")

        if os.environ.get("TERM", "").endswith("256color"):
            return True

        return True

    def colorize(
        self,
        text: str,
        color: Optional[str] = None,
        style: Optional[str] = None,
        bg_color: Optional[str] = None,
    ) -> str:
        """为文本添加颜色和样式。

        Args:
            text: 原始文本。
            color: 前景色名称。
            style: 样式名称（bold/dim/underline等）。
            bg_color: 背景色名称。

        Returns:
            带颜色代码的文本。
        """
        if not self.supports_color:
            return text

        parts: List[str] = []

        if bg_color:
            bg_code = self.BG_CODES.get(bg_color, "")
            if bg_code:
                parts.append(bg_code)

        if color:
            color_code = self.COLOR_CODES.get(color, "")
            if color_code:
                parts.append(color_code)

        if style:
            style_code = self.STYLE_CODES.get(style, "")
            if style_code:
                parts.append(style_code)

        prefix = "".join(parts)
        reset = self.STYLE_CODES.get("reset", "")

        return f"{prefix}{text}{reset}"

    def primary(self, text: str, style: Optional[str] = None) -> str:
        """使用主色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("primary", "cyan"), style)

    def secondary(self, text: str, style: Optional[str] = None) -> str:
        """使用次要色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("secondary", "blue"), style)

    def success(self, text: str, style: Optional[str] = None) -> str:
        """使用成功色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("success", "green"), style)

    def warning(self, text: str, style: Optional[str] = None) -> str:
        """使用警告色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("warning", "yellow"), style)

    def error(self, text: str, style: Optional[str] = None) -> str:
        """使用错误色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("error", "red"), style)

    def info(self, text: str, style: Optional[str] = None) -> str:
        """使用信息色调输出文本。

        Args:
            text: 文本。
            style: 样式。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("info", "white"), style)

    def muted(self, text: str) -> str:
        """使用弱化色调输出文本。

        Args:
            text: 文本。

        Returns:
            带颜色的文本。
        """
        return self.colorize(text, self.colors.get("muted", "bright_black"))

    def bold(self, text: str) -> str:
        """使用粗体输出文本。

        Args:
            text: 文本。

        Returns:
            粗体文本。
        """
        return self.colorize(text, style="bold")

    def dim(self, text: str) -> str:
        """使用暗色输出文本。

        Args:
            text: 文本。

        Returns:
            暗色文本。
        """
        return self.colorize(text, style="dim")

    @staticmethod
    def reset() -> str:
        """获取重置样式的转义码。

        Returns:
            重置样式转义码字符串。
        """
        return Theme.STYLE_CODES.get("reset", "")

    @staticmethod
    def clear_screen() -> None:
        """清空终端屏幕。"""
        if sys.platform == "win32":
            os.system("cls")
        else:
            print("\033[2J\033[H", end="", flush=True)

    @staticmethod
    def get_terminal_size() -> Tuple[int, int]:
        """获取终端尺寸。

        Returns:
            元组 (宽度, 高度)。
        """
        try:
            size = os.get_terminal_size()
            return size.columns, size.lines
        except OSError:
            return 80, 24

    def from_config(self, config_colors: Dict[str, str]) -> None:
        """从配置字典加载自定义主题颜色。

        Args:
            config_colors: 颜色配置字典。
        """
        if not self.supports_color:
            return

        mapping = {
            "primary_color": "primary",
            "secondary_color": "secondary",
            "success_color": "success",
            "warning_color": "warning",
            "error_color": "error",
            "info_color": "info",
        }

        for config_key, theme_key in mapping.items():
            color_name = config_colors.get(config_key, "")
            if color_name:
                code = self.COLOR_CODES.get(color_name, "")
                if code:
                    self.colors[theme_key] = code
