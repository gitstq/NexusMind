"""
文档处理模块

提供Markdown解析与处理、文本摘要提取、关键词提取、
文本统计、Markdown格式验证与修复和文档元数据提取功能。
"""

import math
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from nexusmind.core.config import Config
from nexusmind.core.utils import read_text_file, write_text_file


class DocModule:
    """文档处理模块。

    提供Markdown解析与处理、文本摘要提取（基于句子重要性）、
    关键词提取（TF-IDF简化版）、文本统计、Markdown格式验证与修复
    和文档元数据提取功能。

    Attributes:
        config: 配置管理器。
        summary_max_sentences: 摘要最大句子数。
        keyword_count: 关键词提取数量。
    """

    def __init__(self, config: Config) -> None:
        """初始化文档处理模块。

        Args:
            config: 配置管理器实例。
        """
        self.config = config
        self.summary_max_sentences: int = config.get("doc.summary_max_sentences", 5)
        self.keyword_count: int = config.get("doc.keyword_count", 10)

    def parse_markdown(self, text: str) -> Dict[str, Any]:
        """解析Markdown文本，提取结构化信息。

        Args:
            text: Markdown文本。

        Returns:
            解析结果字典，包含标题层级、链接、图片、代码块等信息。
        """
        result: Dict[str, Any] = {
            "headings": [],
            "links": [],
            "images": [],
            "code_blocks": [],
            "lists": [],
            "paragraphs": [],
            "metadata": {},
        }

        result["metadata"] = self.extract_metadata(text)

        for line in text.split("\n"):
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if heading_match:
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()
                result["headings"].append({"level": level, "title": title})
                continue

            link_matches = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', line)
            for link_text, link_url in link_matches:
                if line.startswith("!"):
                    result["images"].append({"alt": link_text, "url": link_url})
                else:
                    result["links"].append({"text": link_text, "url": link_url})

            code_block_start = re.match(r'^```(\w*)$', line.strip())
            if code_block_start:
                result["code_blocks"].append({"language": code_block_start.group(1) or "text"})

            list_match = re.match(r'^(\s*)([-*+]|\d+\.)\s+(.+)$', line)
            if list_match:
                indent = len(list_match.group(1))
                result["lists"].append({"indent": indent, "content": list_match.group(3)})

        paragraphs = re.split(r'\n\s*\n', text.strip())
        result["paragraphs"] = [p.strip() for p in paragraphs if p.strip() and not p.strip().startswith("#")]

        return result

    def extract_metadata(self, text: str) -> Dict[str, str]:
        """提取文档元数据（YAML front matter）。

        Args:
            text: 文档文本。

        Returns:
            元数据字典。
        """
        metadata: Dict[str, str] = {}
        match = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.DOTALL)
        if match:
            front_matter = match.group(1)
            for line in front_matter.split("\n"):
                line = line.strip()
                if ":" in line:
                    key, _, value = line.partition(":")
                    metadata[key.strip()] = value.strip().strip('"').strip("'")
        return metadata

    def extract_summary(self, text: str, max_sentences: Optional[int] = None) -> str:
        """提取文本摘要（基于句子重要性的简化版TextRank）。

        通过计算句子之间的相似度，找出最重要的句子组成摘要。

        Args:
            text: 输入文本。
            max_sentences: 最大摘要句子数。为None时使用配置值。

        Returns:
            摘要文本。
        """
        if max_sentences is None:
            max_sentences = self.summary_max_sentences

        sentences = self._split_sentences(text)
        if len(sentences) <= max_sentences:
            return text.strip()

        sentence_vectors = [self._sentence_to_vector(s) for s in sentences]
        n = len(sentences)

        similarity_matrix = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                sim = self._cosine_similarity(sentence_vectors[i], sentence_vectors[j])
                similarity_matrix[i][j] = sim
                similarity_matrix[j][i] = sim

        scores = [0.0] * n
        for _ in range(10):
            new_scores = [0.0] * n
            for i in range(n):
                for j in range(n):
                    if i != j:
                        total_sim = sum(similarity_matrix[j])
                        if total_sim > 0:
                            new_scores[i] += similarity_matrix[j][i] / total_sim * scores[j]
            damping = 0.85
            scores = [damping * ns + (1 - damping) / n for ns in new_scores]

        ranked = sorted(range(n), key=lambda i: scores[i], reverse=True)
        top_indices = sorted(ranked[:max_sentences])

        summary_sentences = [sentences[i] for i in top_indices]
        return " ".join(summary_sentences)

    def _split_sentences(self, text: str) -> List[str]:
        """将文本分割为句子列表。

        Args:
            text: 输入文本。

        Returns:
            句子列表。
        """
        text = re.sub(r'\s+', ' ', text.strip())
        sentences = re.split(r'(?<=[.!?。！？；;])\s+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 5]

    def _sentence_to_vector(self, sentence: str) -> Dict[str, int]:
        """将句子转换为词频向量。

        Args:
            sentence: 句子文本。

        Returns:
            词频字典。
        """
        words = re.findall(r'\w+', sentence.lower())
        return dict(Counter(words))

    def _cosine_similarity(
        self, vec1: Dict[str, int], vec2: Dict[str, int]
    ) -> float:
        """计算两个词频向量的余弦相似度。

        Args:
            vec1: 词频向量1。
            vec2: 词频向量2。

        Returns:
            余弦相似度，范围 [0.0, 1.0]。
        """
        all_words = set(vec1.keys()) | set(vec2.keys())
        if not all_words:
            return 0.0

        dot_product = sum(vec1.get(w, 0) * vec2.get(w, 0) for w in all_words)
        norm1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        norm2 = math.sqrt(sum(v ** 2 for v in vec2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def extract_keywords(
        self, text: str, count: Optional[int] = None
    ) -> List[Tuple[str, float]]:
        """提取关键词（TF-IDF简化版）。

        Args:
            text: 输入文本。
            count: 提取关键词数量。为None时使用配置值。

        Returns:
            关键词列表，每项为 (关键词, 权重) 元组，按权重降序排列。
        """
        if count is None:
            count = self.keyword_count

        sentences = self._split_sentences(text)
        if not sentences:
            sentences = [text]

        n_docs = len(sentences)
        all_words = re.findall(r'\w+', text.lower())
        if not all_words:
            return []

        word_freq = Counter(all_words)

        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "shall", "can",
            "to", "of", "in", "for", "on", "with", "at", "by", "from",
            "as", "into", "through", "during", "before", "after", "above",
            "below", "between", "out", "off", "over", "under", "again",
            "further", "then", "once", "here", "there", "when", "where",
            "why", "how", "all", "each", "every", "both", "few", "more",
            "most", "other", "some", "such", "no", "nor", "not", "only",
            "own", "same", "so", "than", "too", "very", "just", "because",
            "but", "and", "or", "if", "while", "that", "this", "it", "its",
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人",
            "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去",
            "你", "会", "着", "没有", "看", "好", "自己", "这",
        }

        doc_freq: Counter = Counter()
        for sentence in sentences:
            words_in_sentence = set(re.findall(r'\w+', sentence.lower()))
            for word in words_in_sentence:
                doc_freq[word] += 1

        keywords: List[Tuple[str, float]] = []
        for word, freq in word_freq.items():
            if len(word) < 2:
                continue
            if word in stop_words:
                continue

            tf = freq / len(all_words)
            idf = math.log((n_docs + 1) / (doc_freq.get(word, 0) + 1)) + 1
            tfidf = tf * idf
            keywords.append((word, tfidf))

        keywords.sort(key=lambda x: x[1], reverse=True)
        return keywords[:count]

    def text_statistics(self, text: str) -> Dict[str, Any]:
        """计算文本统计信息。

        Args:
            text: 输入文本。

        Returns:
            统计信息字典。
        """
        characters = len(text)
        characters_no_spaces = len(text.replace(" ", "").replace("\n", "").replace("\t", ""))

        words = re.findall(r'\w+', text)
        word_count = len(words)

        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))

        sentences = re.split(r'[.!?。！？；;]+', text)
        sentence_count = len([s for s in sentences if s.strip()])

        paragraphs = re.split(r'\n\s*\n', text)
        paragraph_count = len([p for p in paragraphs if p.strip()])

        lines = text.split("\n")
        line_count = len(lines)
        non_empty_lines = len([l for l in lines if l.strip()])

        avg_word_length = 0.0
        if word_count > 0:
            avg_word_length = sum(len(w) for w in words) / word_count

        reading_time_minutes = 0
        if chinese_chars > 0:
            reading_time_minutes = max(1, int(math.ceil(chinese_chars / 500)))
        elif word_count > 0:
            reading_time_minutes = max(1, int(math.ceil(word_count / 200)))

        return {
            "characters": characters,
            "characters_no_spaces": characters_no_spaces,
            "words": word_count,
            "chinese_chars": chinese_chars,
            "sentences": sentence_count,
            "paragraphs": paragraph_count,
            "lines": line_count,
            "non_empty_lines": non_empty_lines,
            "avg_word_length": round(avg_word_length, 1),
            "reading_time_minutes": reading_time_minutes,
        }

    def validate_markdown(self, text: str) -> Dict[str, Any]:
        """验证Markdown格式并给出修复建议。

        Args:
            text: Markdown文本。

        Returns:
            验证结果字典，包含错误列表和修复后的文本。
        """
        issues: List[Dict[str, str]] = []
        fixed_text = text

        lines = text.split("\n")

        for i, line in enumerate(lines, 1):
            if re.match(r'^#{1,6}[^ #]', line):
                heading = re.match(r'^(#{1,6})([^ #])', line)
                if heading:
                    issues.append({
                        "line": str(i),
                        "type": "warning",
                        "message": f"标题 '{heading.group(1)}' 后缺少空格",
                    })
                    fixed_line = heading.group(1) + " " + heading.group(2)
                    fixed_text = fixed_text.replace(line, fixed_line, 1)

            if re.search(r'(?<!\w)https?://[^\s)]+\)', line) and "[" not in line:
                url_match = re.search(r'(?<!\w)(https?://[^\s)]+)', line)
                if url_match:
                    issues.append({
                        "line": str(i),
                        "type": "info",
                        "message": "裸URL建议使用Markdown链接格式 [text](url)",
                    })

            if line.strip().startswith("- ") and not re.match(r'^(\s*)- ', line):
                issues.append({
                    "line": str(i),
                    "type": "warning",
                    "message": "列表项缩进不一致",
                })

        if text and not text.endswith("\n"):
            issues.append({
                "line": str(len(lines)),
                "type": "info",
                "message": "文件末尾缺少换行符",
            })
            fixed_text = fixed_text + "\n"

        consecutive_blank = 0
        for i, line in enumerate(lines):
            if not line.strip():
                consecutive_blank += 1
                if consecutive_blank > 2:
                    issues.append({
                        "line": str(i + 1),
                        "type": "warning",
                        "message": "存在连续多个空行",
                    })
                    break
            else:
                consecutive_blank = 0

        is_valid = all(
            issue["type"] != "error" for issue in issues
        )

        return {
            "is_valid": is_valid,
            "issues": issues,
            "issue_count": len(issues),
            "fixed_text": fixed_text,
        }

    def process_file(
        self, filepath: str, operations: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """处理文档文件。

        Args:
            filepath: 文件路径。
            operations: 要执行的操作列表。为None时执行所有操作。
                支持: 'statistics', 'summary', 'keywords', 'validate', 'parse'

        Returns:
            处理结果字典。
        """
        content = read_text_file(filepath)
        if content is None:
            return {"error": f"无法读取文件: {filepath}"}

        all_operations = ["statistics", "summary", "keywords", "validate", "parse"]
        ops = operations or all_operations

        result: Dict[str, Any] = {"filepath": filepath, "filename": os.path.basename(filepath)}

        if "statistics" in ops:
            result["statistics"] = self.text_statistics(content)

        if "summary" in ops:
            result["summary"] = self.extract_summary(content)

        if "keywords" in ops:
            result["keywords"] = self.extract_keywords(content)

        if "validate" in ops:
            result["validation"] = self.validate_markdown(content)

        if "parse" in ops:
            result["parsed"] = self.parse_markdown(content)

        return result

    def format_report(self, result: Dict[str, Any]) -> str:
        """格式化文档处理结果为可读报告。

        Args:
            result: process_file 的返回结果。

        Returns:
            格式化的报告字符串。
        """
        if result.get("error"):
            return f"错误: {result['error']}"

        lines: List[str] = []
        lines.append("=" * 60)
        filename = result.get("filename", "N/A")
        lines.append(f"  文档分析报告: {filename}")
        lines.append("=" * 60)
        lines.append("")

        stats = result.get("statistics")
        if stats:
            lines.append("-" * 60)
            lines.append("  文本统计:")
            lines.append("-" * 60)
            lines.append(f"  字符数:       {stats.get('characters', 0)}")
            lines.append(f"  字数:         {stats.get('words', 0)}")
            lines.append(f"  中文字符数:   {stats.get('chinese_chars', 0)}")
            lines.append(f"  句子数:       {stats.get('sentences', 0)}")
            lines.append(f"  段落数:       {stats.get('paragraphs', 0)}")
            lines.append(f"  行数:         {stats.get('lines', 0)}")
            lines.append(f"  阅读时间:     约 {stats.get('reading_time_minutes', 0)} 分钟")
            lines.append("")

        keywords = result.get("keywords")
        if keywords:
            lines.append("-" * 60)
            lines.append("  关键词:")
            lines.append("-" * 60)
            for word, weight in keywords:
                bar = "#" * int(weight * 500)
                lines.append(f"  {word:<20} {bar}")
            lines.append("")

        summary = result.get("summary")
        if summary:
            lines.append("-" * 60)
            lines.append("  摘要:")
            lines.append("-" * 60)
            lines.append(f"  {summary}")
            lines.append("")

        validation = result.get("validation")
        if validation:
            lines.append("-" * 60)
            issues = validation.get("issues", [])
            if issues:
                lines.append(f"  格式检查 ({len(issues)} 个提示):")
                for issue in issues:
                    icon = {"error": "X", "warning": "!", "info": "i"}.get(
                        issue.get("type", "info"), "?"
                    )
                    lines.append(f"  [{icon}] 行 {issue['line']}: {issue['message']}")
            else:
                lines.append("  格式检查: 通过")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)
