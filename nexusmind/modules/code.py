"""
代码分析模块

提供代码文件统计、编程语言检测、代码复杂度估算、
目录结构树生成和批量分析功能。
"""

import os
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from nexusmind.core.config import Config
from nexusmind.core.utils import format_file_size


# 编程语言与文件扩展名映射
LANGUAGE_MAP: Dict[str, List[str]] = {
    "Python": [".py", ".pyw", ".pyx", ".pyi"],
    "JavaScript": [".js", ".jsx", ".mjs", ".cjs"],
    "TypeScript": [".ts", ".tsx", ".mts", ".cts"],
    "Java": [".java"],
    "C": [".c", ".h"],
    "C++": [".cpp", ".cc", ".cxx", ".hpp", ".hxx", ".h++"],
    "C#": [".cs"],
    "Go": [".go"],
    "Rust": [".rs"],
    "Ruby": [".rb", ".erb"],
    "PHP": [".php", ".phtml"],
    "Swift": [".swift"],
    "Kotlin": [".kt", ".kts"],
    "Scala": [".scala"],
    "Shell": [".sh", ".bash", ".zsh", ".fish"],
    "HTML": [".html", ".htm"],
    "CSS": [".css", ".scss", ".sass", ".less"],
    "SQL": [".sql"],
    "Markdown": [".md", ".markdown"],
    "JSON": [".json"],
    "YAML": [".yaml", ".yml"],
    "XML": [".xml", ".xsl", ".xsd"],
    "Lua": [".lua"],
    "Perl": [".pl", ".pm"],
    "R": [".r", ".R"],
    "Dart": [".dart"],
    "Vue": [".vue"],
    "Svelte": [".svelte"],
}

# 扩展名到语言的反向映射
EXTENSION_MAP: Dict[str, str] = {}
for lang, extensions in LANGUAGE_MAP.items():
    for ext in extensions:
        EXTENSION_MAP[ext] = lang


class CodeModule:
    """代码分析模块。

    提供代码文件统计、编程语言检测、代码复杂度估算、
    目录结构树生成和批量分析功能。

    Attributes:
        config: 配置管理器。
        max_file_size: 最大分析文件大小（字节）。
        exclude_dirs: 排除的目录名列表。
        exclude_extensions: 排除的文件扩展名列表。
    """

    def __init__(self, config: Config) -> None:
        """初始化代码分析模块。

        Args:
            config: 配置管理器实例。
        """
        self.config = config
        self.max_file_size: int = config.get("code.max_file_size", 1048576)
        self.exclude_dirs: List[str] = config.get(
            "code.exclude_dirs",
            [".git", "__pycache__", "node_modules", ".venv", "venv", "env"],
        )
        self.exclude_extensions: Set[str] = set(
            config.get("code.exclude_extensions", [".pyc", ".pyo", ".so", ".dylib", ".dll"])
        )

    def detect_language(self, filepath: str) -> str:
        """根据文件扩展名检测编程语言。

        Args:
            filepath: 文件路径。

        Returns:
            编程语言名称，未知语言返回 'Unknown'。
        """
        _, ext = os.path.splitext(filepath)
        return EXTENSION_MAP.get(ext.lower(), "Unknown")

    def analyze_file(self, filepath: str) -> Dict[str, Any]:
        """分析单个代码文件。

        Args:
            filepath: 文件路径。

        Returns:
            文件分析结果字典。
        """
        result: Dict[str, Any] = {
            "filepath": filepath,
            "filename": os.path.basename(filepath),
            "language": self.detect_language(filepath),
            "lines": 0,
            "code_lines": 0,
            "comment_lines": 0,
            "blank_lines": 0,
            "characters": 0,
            "file_size": 0,
            "complexity": 0,
            "error": None,
        }

        try:
            stat = os.stat(filepath)
            result["file_size"] = stat.st_size

            if stat.st_size > self.max_file_size:
                result["error"] = f"文件过大（{format_file_size(stat.st_size)}）"
                return result

            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            lines = content.split("\n")
            result["lines"] = len(lines)
            result["characters"] = len(content)

            code_lines = 0
            comment_lines = 0
            blank_lines = 0
            in_block_comment = False

            for line in lines:
                stripped = line.strip()

                if not stripped:
                    blank_lines += 1
                    continue

                if in_block_comment:
                    comment_lines += 1
                    if "*/" in stripped:
                        in_block_comment = False
                    continue

                if stripped.startswith("/*"):
                    comment_lines += 1
                    if "*/" not in stripped[2:]:
                        in_block_comment = True
                    continue

                if stripped.startswith("#") or stripped.startswith("//"):
                    comment_lines += 1
                    continue

                if stripped.startswith('"""') or stripped.startswith("'''"):
                    comment_lines += 1
                    continue

                code_lines += 1

            result["code_lines"] = code_lines
            result["comment_lines"] = comment_lines
            result["blank_lines"] = blank_lines
            result["complexity"] = self._estimate_complexity(content)

        except (OSError, IOError, PermissionError) as e:
            result["error"] = str(e)

        return result

    def _estimate_complexity(self, code: str) -> int:
        """估算代码的圈复杂度（简化版）。

        通过统计控制流关键字的出现次数来估算圈复杂度。

        Args:
            code: 源代码文本。

        Returns:
            估算的圈复杂度值。
        """
        complexity = 1

        patterns = [
            r'\bif\b',
            r'\belif\b',
            r'\belse\s*:',
            r'\bfor\b',
            r'\bwhile\b',
            r'\bexcept\b',
            r'\bfinally\b',
            r'\bwith\b',
            r'\band\b',
            r'\bor\b',
            r'\bcase\b',
            r'\bcatch\b',
            r'\bdefault\b',
        ]

        for pattern in patterns:
            complexity += len(re.findall(pattern, code))

        return complexity

    def analyze_directory(
        self,
        dirpath: str,
        recursive: bool = True,
    ) -> Dict[str, Any]:
        """分析目录中的所有代码文件。

        Args:
            dirpath: 目录路径。
            recursive: 是否递归分析子目录。

        Returns:
            目录分析结果字典。
        """
        results: List[Dict[str, Any]] = []
        language_stats: Dict[str, Dict[str, int]] = {}
        total_lines = 0
        total_files = 0
        total_size = 0
        errors: List[str] = []

        if not os.path.isdir(dirpath):
            return {
                "path": dirpath,
                "error": f"目录不存在: {dirpath}",
                "files": [],
                "total_files": 0,
                "total_lines": 0,
                "language_stats": {},
            }

        for root, dirs, files in os.walk(dirpath):
            if not recursive and root != dirpath:
                continue

            dirs[:] = [
                d
                for d in dirs
                if d not in self.exclude_dirs and not d.startswith(".")
            ]

            for filename in sorted(files):
                _, ext = os.path.splitext(filename)
                if ext.lower() in self.exclude_extensions:
                    continue

                filepath = os.path.join(root, filename)
                file_result = self.analyze_file(filepath)
                results.append(file_result)

                if file_result.get("error"):
                    errors.append(f"{filepath}: {file_result['error']}")
                    continue

                total_files += 1
                total_lines += file_result.get("lines", 0)
                total_size += file_result.get("file_size", 0)

                lang = file_result.get("language", "Unknown")
                if lang not in language_stats:
                    language_stats[lang] = {
                        "files": 0,
                        "lines": 0,
                        "code_lines": 0,
                        "comment_lines": 0,
                        "blank_lines": 0,
                    }
                language_stats[lang]["files"] += 1
                language_stats[lang]["lines"] += file_result.get("lines", 0)
                language_stats[lang]["code_lines"] += file_result.get("code_lines", 0)
                language_stats[lang]["comment_lines"] += file_result.get("comment_lines", 0)
                language_stats[lang]["blank_lines"] += file_result.get("blank_lines", 0)

        sorted_languages = sorted(
            language_stats.items(), key=lambda x: x[1]["lines"], reverse=True
        )
        language_stats_sorted = {k: v for k, v in sorted_languages}

        return {
            "path": dirpath,
            "files": results,
            "total_files": total_files,
            "total_lines": total_lines,
            "total_size": total_size,
            "total_size_formatted": format_file_size(total_size),
            "language_stats": language_stats_sorted,
            "errors": errors,
        }

    def generate_tree(
        self,
        dirpath: str,
        max_depth: int = 5,
        show_hidden: bool = False,
    ) -> str:
        """生成目录结构树。

        Args:
            dirpath: 目录路径。
            max_depth: 最大显示深度。
            show_hidden: 是否显示隐藏文件。

        Returns:
            目录结构树字符串。
        """
        if not os.path.isdir(dirpath):
            return f"目录不存在: {dirpath}"

        lines: List[str] = [os.path.basename(dirpath) + "/"]
        self._build_tree(dirpath, lines, "", max_depth, 0, show_hidden)
        return "\n".join(lines)

    def _build_tree(
        self,
        dirpath: str,
        lines: List[str],
        prefix: str,
        max_depth: int,
        current_depth: int,
        show_hidden: bool,
    ) -> None:
        """递归构建目录树。

        Args:
            dirpath: 当前目录路径。
            lines: 输出行列表。
            prefix: 当前行前缀。
            max_depth: 最大深度。
            current_depth: 当前深度。
            show_hidden: 是否显示隐藏文件。
        """
        if current_depth >= max_depth:
            return

        try:
            entries = sorted(os.listdir(dirpath))
        except (OSError, PermissionError):
            return

        if not show_hidden:
            entries = [e for e in entries if not e.startswith(".")]

        entries = [e for e in entries if e not in self.exclude_dirs]

        dirs = [e for e in entries if os.path.isdir(os.path.join(dirpath, e))]
        files = [e for e in entries if os.path.isfile(os.path.join(dirpath, e))]

        all_entries = dirs + files

        for i, entry in enumerate(all_entries):
            is_last = i == len(all_entries) - 1
            connector = "`-- " if is_last else "|-- "
            child_prefix = "    " if is_last else "|   "

            entry_path = os.path.join(dirpath, entry)
            if os.path.isdir(entry_path):
                lines.append(f"{prefix}{connector}{entry}/")
                self._build_tree(
                    entry_path, lines, prefix + child_prefix,
                    max_depth, current_depth + 1, show_hidden,
                )
            else:
                lang = self.detect_language(entry)
                if lang != "Unknown":
                    lines.append(f"{prefix}{connector}{entry} ({lang})")
                else:
                    lines.append(f"{prefix}{connector}{entry}")

    def format_report(self, analysis: Dict[str, Any]) -> str:
        """格式化分析结果为可读报告。

        Args:
            analysis: analyze_directory 的返回结果。

        Returns:
            格式化的报告字符串。
        """
        if analysis.get("error"):
            return f"错误: {analysis['error']}"

        lines: List[str] = []
        lines.append("=" * 60)
        lines.append(f"  代码分析报告: {analysis.get('path', 'N/A')}")
        lines.append("=" * 60)
        lines.append("")

        lines.append(f"  总文件数:   {analysis.get('total_files', 0)}")
        lines.append(f"  总代码行数: {analysis.get('total_lines', 0)}")
        lines.append(f"  总大小:     {analysis.get('total_size_formatted', '0 B')}")
        lines.append("")

        lang_stats = analysis.get("language_stats", {})
        if lang_stats:
            lines.append("-" * 60)
            lines.append("  语言统计:")
            lines.append("-" * 60)
            lines.append(f"  {'语言':<15} {'文件数':>8} {'代码行':>10} {'注释行':>10} {'空行':>10}")
            lines.append(f"  {'-'*15} {'-'*8} {'-'*10} {'-'*10} {'-'*10}")

            for lang, stats in lang_stats.items():
                lines.append(
                    f"  {lang:<15} {stats['files']:>8} "
                    f"{stats['code_lines']:>10} {stats['comment_lines']:>10} "
                    f"{stats['blank_lines']:>10}"
                )
            lines.append("")

        errors = analysis.get("errors", [])
        if errors:
            lines.append("-" * 60)
            lines.append(f"  错误 ({len(errors)}):")
            lines.append("-" * 60)
            for err in errors[:10]:
                lines.append(f"  - {err}")
            if len(errors) > 10:
                lines.append(f"  ... 还有 {len(errors) - 10} 个错误")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)
