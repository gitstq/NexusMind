"""
知识管理模块

提供知识条目CRUD、标签系统、全文搜索（基于TF-IDF）、
知识条目分类、导入/导出和知识条目关联功能。
"""

import json
import math
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Set, Tuple

from nexusmind.core.config import Config
from nexusmind.core.storage import Storage
from nexusmind.core.utils import (
    calculate_similarity,
    generate_id,
    get_timestamp,
    read_text_file,
    write_text_file,
)

COLLECTION_KNOWLEDGE = "knowledge"
COLLECTION_TAGS = "knowledge_tags"


class KnowledgeModule:
    """知识管理模块。

    提供知识条目CRUD、标签系统、全文搜索（基于TF-IDF简化版）、
    知识条目分类、导入/导出和知识条目关联功能。

    Attributes:
        config: 配置管理器。
        storage: 存储引擎。
        max_search_results: 最大搜索结果数量。
        min_keyword_length: 最小关键词长度。
    """

    def __init__(self, config: Config, storage: Storage) -> None:
        """初始化知识管理模块。

        Args:
            config: 配置管理器实例。
            storage: 存储引擎实例。
        """
        self.config = config
        self.storage = storage
        self.max_search_results: int = config.get(
            "knowledge.max_search_results", 20
        )
        self.min_keyword_length: int = config.get(
            "knowledge.min_keyword_length", 2
        )

    def create_entry(
        self,
        title: str,
        content: str,
        category: str = "",
        tags: Optional[List[str]] = None,
        source: str = "",
        related_ids: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """创建知识条目。

        Args:
            title: 条目标题。
            content: 条目内容。
            category: 分类名称。
            tags: 标签列表。
            source: 信息来源。
            related_ids: 关联条目ID列表。

        Returns:
            创建的知识条目，失败返回None。
        """
        entry_id = generate_id("knl")
        tags = tags or []
        related_ids = related_ids or []

        keywords = self._extract_keywords(content)
        summary = self._generate_summary(content)

        entry = {
            "title": title,
            "content": content,
            "category": category,
            "tags": tags,
            "source": source,
            "related_ids": related_ids,
            "keywords": keywords,
            "summary": summary,
        }

        record_id = self.storage.create(COLLECTION_KNOWLEDGE, entry, entry_id)
        if record_id:
            for tag in tags:
                self._add_tag_index(tag, record_id)
            return self.storage.read(COLLECTION_KNOWLEDGE, record_id)
        return None

    def read_entry(self, entry_id: str) -> Optional[Dict[str, Any]]:
        """读取知识条目。

        Args:
            entry_id: 条目ID。

        Returns:
            知识条目数据，不存在返回None。
        """
        return self.storage.read(COLLECTION_KNOWLEDGE, entry_id)

    def update_entry(
        self,
        entry_id: str,
        updates: Dict[str, Any],
    ) -> bool:
        """更新知识条目。

        Args:
            entry_id: 条目ID。
            updates: 要更新的字段。

        Returns:
            更新成功返回True，失败返回False。
        """
        existing = self.storage.read(COLLECTION_KNOWLEDGE, entry_id)
        if existing is None:
            return False

        if "content" in updates:
            updates["keywords"] = self._extract_keywords(updates["content"])
            updates["summary"] = self._generate_summary(updates["content"])

        if "tags" in updates:
            old_tags = set(existing.get("tags", []))
            new_tags = set(updates["tags"])
            for tag in old_tags - new_tags:
                self._remove_tag_index(tag, entry_id)
            for tag in new_tags - old_tags:
                self._add_tag_index(tag, entry_id)

        return self.storage.update(COLLECTION_KNOWLEDGE, entry_id, updates)

    def delete_entry(self, entry_id: str) -> bool:
        """删除知识条目。

        Args:
            entry_id: 条目ID。

        Returns:
            删除成功返回True，失败返回False。
        """
        entry = self.storage.read(COLLECTION_KNOWLEDGE, entry_id)
        if entry:
            for tag in entry.get("tags", []):
                self._remove_tag_index(tag, entry_id)

        return self.storage.delete(COLLECTION_KNOWLEDGE, entry_id)

    def list_entries(
        self,
        category: str = "",
        tag: str = "",
        sort_by: str = "_created_at",
        reverse: bool = True,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """列出知识条目。

        Args:
            category: 按分类过滤。
            tag: 按标签过滤。
            sort_by: 排序字段。
            reverse: 是否倒序排列。
            limit: 最大返回数量。

        Returns:
            知识条目列表。
        """
        entries = self.storage.list_all(
            COLLECTION_KNOWLEDGE, sort_by=sort_by, reverse=reverse, limit=0
        )

        if category:
            entries = [e for e in entries if e.get("category") == category]

        if tag:
            entries = [e for e in entries if tag in e.get("tags", [])]

        if limit > 0:
            entries = entries[:limit]

        return entries

    def search(
        self,
        query: str,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """全文搜索知识条目。

        使用TF-IDF简化版进行全文搜索，返回按相关度排序的结果。

        Args:
            query: 搜索查询文本。
            limit: 最大返回数量。为None时使用配置值。

        Returns:
            搜索结果列表，每项包含条目数据和相关度分数。
        """
        if limit is None:
            limit = self.max_search_results

        query_words = self._tokenize(query)
        if not query_words:
            return []

        all_entries = self.storage.list_all(COLLECTION_KNOWLEDGE, limit=0)

        scored_entries: List[Tuple[float, Dict[str, Any]]] = []
        for entry in all_entries:
            score = self._calculate_relevance(query_words, entry)
            if score > 0:
                scored_entries.append((score, entry))

        scored_entries.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, entry in scored_entries[:limit]:
            result = dict(entry)
            result["_relevance_score"] = round(score, 4)
            results.append(result)

        return results

    def _calculate_relevance(
        self, query_words: List[str], entry: Dict[str, Any]
    ) -> float:
        """计算查询与条目的相关度分数。

        Args:
            query_words: 查询词列表。
            entry: 知识条目。

        Returns:
            相关度分数。
        """
        title = entry.get("title", "").lower()
        content = entry.get("content", "").lower()
        keywords = [k.lower() for k in entry.get("keywords", [])]
        tags = [t.lower() for t in entry.get("tags", [])]
        category = entry.get("category", "").lower()

        title_words = set(self._tokenize(title))
        content_words = set(self._tokenize(content))

        score = 0.0

        for qw in query_words:
            qw_lower = qw.lower()

            if qw_lower in title_words:
                score += 3.0

            if qw_lower in content_words:
                score += 1.0

            if qw_lower in [k.lower() for k in keywords]:
                score += 2.5

            if qw_lower in tags:
                score += 2.0

            if qw_lower == category:
                score += 1.5

            for tw in title_words:
                if qw_lower in tw or tw in qw_lower:
                    score += 0.5
                    break

        if not score:
            title_sim = calculate_similarity(" ".join(query_words), title)
            content_sim = calculate_similarity(" ".join(query_words), content)
            score = title_sim * 2.0 + content_sim * 0.5

        return score

    def _tokenize(self, text: str) -> List[str]:
        """文本分词。

        对中文进行字符级分词，对英文进行单词级分词。

        Args:
            text: 输入文本。

        Returns:
            分词结果列表。
        """
        tokens: List[str] = []
        chinese_chars = re.findall(r'[\u4e00-\u9fff]+', text)
        for segment in chinese_chars:
            for i in range(len(segment)):
                for j in range(i + 1, min(i + 4, len(segment) + 1)):
                    tokens.append(segment[i:j])

        english_words = re.findall(r'[a-zA-Z]+', text.lower())
        tokens.extend(english_words)

        tokens = [t for t in tokens if len(t) >= self.min_keyword_length]
        return tokens

    def _extract_keywords(self, text: str, count: int = 10) -> List[str]:
        """从文本中提取关键词。

        Args:
            text: 输入文本。
            count: 关键词数量。

        Returns:
            关键词列表。
        """
        words = self._tokenize(text)
        if not words:
            return []

        word_freq = Counter(words)

        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "have", "has", "had", "do", "does", "did", "will", "would",
            "could", "should", "may", "might", "can", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "and", "or",
            "not", "this", "that", "it", "but", "if",
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人",
            "都", "一", "上", "也", "很", "到", "说", "要", "去", "你",
        }

        filtered = {w: f for w, f in word_freq.items() if w not in stop_words}
        sorted_words = sorted(filtered.items(), key=lambda x: x[1], reverse=True)
        return [w for w, _ in sorted_words[:count]]

    def _generate_summary(self, text: str, max_length: int = 200) -> str:
        """生成文本摘要。

        Args:
            text: 输入文本。
            max_length: 摘要最大长度。

        Returns:
            摘要文本。
        """
        text = text.strip()
        if len(text) <= max_length:
            return text

        sentences = re.split(r'[.!?。！？；;\n]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        summary_parts: List[str] = []
        current_length = 0

        for sentence in sentences:
            if current_length + len(sentence) > max_length:
                break
            summary_parts.append(sentence)
            current_length += len(sentence)

        result = "".join(summary_parts)
        if len(result) < len(text):
            result = result.rstrip() + "..."

        return result

    def _add_tag_index(self, tag: str, entry_id: str) -> None:
        """添加标签索引。

        Args:
            tag: 标签名称。
            entry_id: 条目ID。
        """
        tag_record = self.storage.find(COLLECTION_TAGS, {"tag": tag})
        if tag_record:
            tag_id = tag_record[0].get("_id", "")
            entry_ids = tag_record[0].get("entry_ids", [])
            if entry_id not in entry_ids:
                entry_ids.append(entry_id)
                self.storage.update(COLLECTION_TAGS, tag_id, {"entry_ids": entry_ids})
        else:
            self.storage.create(COLLECTION_TAGS, {
                "tag": tag,
                "entry_ids": [entry_id],
            })

    def _remove_tag_index(self, tag: str, entry_id: str) -> None:
        """移除标签索引。

        Args:
            tag: 标签名称。
            entry_id: 条目ID。
        """
        tag_record = self.storage.find(COLLECTION_TAGS, {"tag": tag})
        if tag_record:
            tag_id = tag_record[0].get("_id", "")
            entry_ids = [eid for eid in tag_record[0].get("entry_ids", []) if eid != entry_id]
            if entry_ids:
                self.storage.update(COLLECTION_TAGS, tag_id, {"entry_ids": entry_ids})
            else:
                self.storage.delete(COLLECTION_TAGS, tag_id)

    def list_tags(self) -> List[Dict[str, Any]]:
        """列出所有标签及其使用次数。

        Returns:
            标签列表，每项包含标签名和使用次数。
        """
        tags = self.storage.list_all(COLLECTION_TAGS)
        result = []
        for tag_record in tags:
            result.append({
                "tag": tag_record.get("tag", ""),
                "count": len(tag_record.get("entry_ids", [])),
            })
        result.sort(key=lambda x: x["count"], reverse=True)
        return result

    def list_categories(self) -> List[Dict[str, Any]]:
        """列出所有分类及其条目数量。

        Returns:
            分类列表，每项包含分类名和条目数量。
        """
        entries = self.storage.list_all(COLLECTION_KNOWLEDGE)
        category_count: Counter = Counter()
        for entry in entries:
            cat = entry.get("category", "未分类")
            if not cat:
                cat = "未分类"
            category_count[cat] += 1

        return [
            {"category": cat, "count": count}
            for cat, count in category_count.most_common()
        ]

    def export_entries(
        self,
        output_path: str,
        format_type: str = "json",
        entry_ids: Optional[List[str]] = None,
    ) -> bool:
        """导出知识条目。

        Args:
            output_path: 输出文件路径。
            format_type: 导出格式（json/markdown）。
            entry_ids: 要导出的条目ID列表。为None时导出全部。

        Returns:
            导出成功返回True，失败返回False。
        """
        if entry_ids:
            entries = []
            for eid in entry_ids:
                entry = self.storage.read(COLLECTION_KNOWLEDGE, eid)
                if entry:
                    entries.append(entry)
        else:
            entries = self.storage.list_all(COLLECTION_KNOWLEDGE)

        if format_type == "json":
            export_data = {
                "version": "1.0.0",
                "exported_at": get_timestamp(),
                "count": len(entries),
                "entries": entries,
            }
            return write_text_file(output_path, json.dumps(
                export_data, indent=2, ensure_ascii=False
            ))

        elif format_type == "markdown":
            lines: List[str] = []
            lines.append(f"# 知识库导出")
            lines.append(f"")
            lines.append(f"导出时间: {get_timestamp()}")
            lines.append(f"条目数量: {len(entries)}")
            lines.append(f"")
            lines.append("---")
            lines.append("")

            for entry in entries:
                lines.append(f"## {entry.get('title', '无标题')}")
                lines.append("")
                meta_parts = []
                if entry.get("category"):
                    meta_parts.append(f"分类: {entry['category']}")
                if entry.get("tags"):
                    meta_parts.append(f"标签: {', '.join(entry['tags'])}")
                if entry.get("source"):
                    meta_parts.append(f"来源: {entry['source']}")
                if meta_parts:
                    lines.append(" | ".join(meta_parts))
                    lines.append("")
                lines.append(entry.get("content", ""))
                lines.append("")
                lines.append("---")
                lines.append("")

            return write_text_file(output_path, "\n".join(lines))

        return False

    def import_entries(
        self,
        input_path: str,
        format_type: str = "json",
        overwrite: bool = False,
    ) -> Tuple[int, List[str]]:
        """导入知识条目。

        Args:
            input_path: 输入文件路径。
            format_type: 导入格式（json/markdown）。
            overwrite: 是否覆盖已有条目。

        Returns:
            元组 (成功导入数量, 错误信息列表)。
        """
        content = read_text_file(input_path)
        if content is None:
            return 0, [f"无法读取文件: {input_path}"]

        imported = 0
        errors: List[str] = []

        if format_type == "json":
            try:
                data = json.loads(content)
                entries = data.get("entries", [])
                if not isinstance(entries, list):
                    return 0, ["JSON格式错误: 缺少 entries 列表"]

                for entry_data in entries:
                    title = entry_data.get("title", "")
                    if not title:
                        errors.append("跳过: 条目缺少标题")
                        continue

                    result = self.create_entry(
                        title=title,
                        content=entry_data.get("content", ""),
                        category=entry_data.get("category", ""),
                        tags=entry_data.get("tags", []),
                        source=entry_data.get("source", ""),
                    )
                    if result:
                        imported += 1
                    else:
                        errors.append(f"导入失败: {title}")

            except json.JSONDecodeError as e:
                return 0, [f"JSON解析错误: {e}"]

        elif format_type == "markdown":
            sections = re.split(r'\n---\n', content)
            for section in sections:
                section = section.strip()
                if not section:
                    continue

                title_match = re.match(r'^##\s+(.+)$', section, re.MULTILINE)
                title = title_match.group(1).strip() if title_match else "导入的条目"

                content_match = re.sub(r'^##\s+.+$', '', section, flags=re.MULTILINE)
                content_match = re.sub(r'^#.*$', '', content_match, flags=re.MULTILINE)
                content_text = content_match.strip()

                result = self.create_entry(
                    title=title,
                    content=content_text,
                )
                if result:
                    imported += 1
                else:
                    errors.append(f"导入失败: {title}")

        return imported, errors

    def get_related_entries(self, entry_id: str) -> List[Dict[str, Any]]:
        """获取关联的知识条目。

        Args:
            entry_id: 条目ID。

        Returns:
            关联条目列表。
        """
        entry = self.storage.read(COLLECTION_KNOWLEDGE, entry_id)
        if entry is None:
            return []

        related_ids = entry.get("related_ids", [])
        results = []
        for rid in related_ids:
            related = self.storage.read(COLLECTION_KNOWLEDGE, rid)
            if related:
                results.append(related)

        return results

    def find_similar(
        self, entry_id: str, limit: int = 5
    ) -> List[Dict[str, Any]]:
        """查找相似的知识条目。

        Args:
            entry_id: 条目ID。
            limit: 最大返回数量。

        Returns:
            相似条目列表，按相似度排序。
        """
        entry = self.storage.read(COLLECTION_KNOWLEDGE, entry_id)
        if entry is None:
            return []

        target_text = f"{entry.get('title', '')} {entry.get('content', '')}"
        all_entries = self.storage.list_all(COLLECTION_KNOWLEDGE)

        scored: List[Tuple[float, Dict[str, Any]]] = []
        for other in all_entries:
            if other.get("_id") == entry_id:
                continue
            other_text = f"{other.get('title', '')} {other.get('content', '')}"
            sim = calculate_similarity(target_text, other_text)
            if sim > 0.1:
                result = dict(other)
                result["_similarity"] = round(sim, 4)
                scored.append((sim, result))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:limit]]

    def get_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息。

        Returns:
            统计信息字典。
        """
        entries = self.storage.list_all(COLLECTION_KNOWLEDGE)
        tags = self.list_tags()
        categories = self.list_categories()

        return {
            "total_entries": len(entries),
            "total_tags": len(tags),
            "total_categories": len(categories),
            "tags": tags[:10],
            "categories": categories[:10],
        }
