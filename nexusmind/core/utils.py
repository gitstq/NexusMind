"""
工具函数模块

提供NexusMind各模块共用的工具函数，包括时间格式化、文本处理、
文件操作等通用功能。
"""

import os
import re
import json
import hashlib
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


def get_timestamp() -> str:
    """获取当前时间戳字符串。

    Returns:
        格式为 'YYYY-MM-DD HH:MM:SS' 的时间戳字符串。
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_timestamp_iso() -> str:
    """获取ISO格式时间戳字符串。

    Returns:
        ISO 8601格式的时间戳字符串。
    """
    return datetime.now().isoformat()


def parse_timestamp(ts_str: str) -> Optional[datetime]:
    """解析时间戳字符串为datetime对象。

    Args:
        ts_str: 时间戳字符串，支持多种格式。

    Returns:
        解析成功返回datetime对象，失败返回None。
    """
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(ts_str, fmt)
        except (ValueError, TypeError):
            continue
    return None


def format_file_size(size_bytes: int) -> str:
    """将字节数格式化为人类可读的文件大小。

    Args:
        size_bytes: 文件大小（字节）。

    Returns:
        格式化后的文件大小字符串，如 '1.5 MB'。
    """
    if size_bytes < 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = 0
    size = float(size_bytes)
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1
    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    return f"{size:.1f} {units[unit_index]}"


def format_duration(seconds: float) -> str:
    """将秒数格式化为人类可读的时长。

    Args:
        seconds: 时长（秒）。

    Returns:
        格式化后的时长字符串，如 '1h 23m 45s'。
    """
    if seconds < 0:
        return "0s"
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if secs > 0 or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本到指定长度。

    Args:
        text: 原始文本。
        max_length: 最大长度。
        suffix: 截断后添加的后缀。

    Returns:
        截断后的文本。
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def count_tokens_estimate(text: str) -> int:
    """估算文本的token数量（简化版）。

    使用简单的启发式方法估算token数量：
    - 英文约4个字符一个token
    - 中文约1.5个字符一个token

    Args:
        text: 输入文本。

    Returns:
        估算的token数量。
    """
    if not text:
        return 0
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    other_chars = len(text) - chinese_chars
    tokens = int(chinese_chars / 1.5 + other_chars / 4)
    return max(tokens, 1)


def generate_id(prefix: str = "") -> str:
    """生成唯一ID。

    Args:
        prefix: ID前缀。

    Returns:
        格式为 '{prefix}_{timestamp}_{hash}' 的唯一ID。
    """
    timestamp = str(int(time.time() * 1000))
    raw = f"{prefix}{timestamp}{os.urandom(8).hex()}"
    hash_val = hashlib.md5(raw.encode()).hexdigest()[:8]
    if prefix:
        return f"{prefix}_{timestamp}_{hash_val}"
    return f"{timestamp}_{hash_val}"


def safe_json_loads(text: str, default: Any = None) -> Any:
    """安全地解析JSON字符串。

    Args:
        text: JSON字符串。
        default: 解析失败时返回的默认值。

    Returns:
        解析成功返回解析结果，失败返回默认值。
    """
    if default is None:
        default = {}
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, indent: int = 2) -> str:
    """安全地将对象序列化为JSON字符串。

    Args:
        obj: 要序列化的对象。
        indent: 缩进空格数。

    Returns:
        JSON字符串。
    """
    try:
        return json.dumps(obj, indent=indent, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return json.dumps({}, indent=indent)


def ensure_directory(path: str) -> bool:
    """确保目录存在，不存在则创建。

    Args:
        path: 目录路径。

    Returns:
        目录是否存在或创建成功返回True，失败返回False。
    """
    try:
        os.makedirs(path, exist_ok=True)
        return True
    except (OSError, PermissionError):
        return False


def read_text_file(filepath: str, encoding: str = "utf-8") -> Optional[str]:
    """读取文本文件内容。

    Args:
        filepath: 文件路径。
        encoding: 文件编码。

    Returns:
        读取成功返回文件内容，失败返回None。
    """
    try:
        with open(filepath, "r", encoding=encoding) as f:
            return f.read()
    except (OSError, IOError, UnicodeDecodeError):
        return None


def write_text_file(
    filepath: str, content: str, encoding: str = "utf-8"
) -> bool:
    """写入文本文件。

    Args:
        filepath: 文件路径。
        content: 文件内容。
        encoding: 文件编码。

    Returns:
        写入成功返回True，失败返回False。
    """
    try:
        directory = os.path.dirname(filepath)
        if directory:
            ensure_directory(directory)
        with open(filepath, "w", encoding=encoding) as f:
            f.write(content)
        return True
    except (OSError, IOError, PermissionError):
        return False


def split_text_by_paragraphs(text: str) -> List[str]:
    """按段落分割文本。

    Args:
        text: 输入文本。

    Returns:
        段落列表（去除空段落）。
    """
    paragraphs = re.split(r'\n\s*\n', text.strip())
    return [p.strip() for p in paragraphs if p.strip()]


def extract_urls(text: str) -> List[str]:
    """从文本中提取URL。

    Args:
        text: 输入文本。

    Returns:
        URL列表。
    """
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    return re.findall(url_pattern, text)


def clean_whitespace(text: str) -> str:
    """清理文本中的多余空白。

    Args:
        text: 输入文本。

    Returns:
        清理后的文本。
    """
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def merge_dicts(base: Dict, override: Dict) -> Dict:
    """深度合并两个字典。

    Args:
        base: 基础字典。
        override: 覆盖字典。

    Returns:
        合并后的新字典。
    """
    result = base.copy()
    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def calculate_similarity(text1: str, text2: str) -> float:
    """计算两段文本的相似度（基于词频的余弦相似度简化版）。

    Args:
        text1: 第一段文本。
        text2: 第二段文本。

    Returns:
        相似度分数，范围 [0.0, 1.0]。
    """
    def tokenize(t: str) -> List[str]:
        return re.findall(r'\w+', t.lower())

    words1 = tokenize(text1)
    words2 = tokenize(text2)

    if not words1 or not words2:
        return 0.0

    all_words = set(words1) | set(words2)
    freq1 = {w: words1.count(w) for w in all_words}
    freq2 = {w: words2.count(w) for w in all_words}

    dot_product = sum(freq1[w] * freq2[w] for w in all_words)
    norm1 = sum(v ** 2 for v in freq1.values()) ** 0.5
    norm2 = sum(v ** 2 for v in freq2.values()) ** 0.5

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot_product / (norm1 * norm2)
