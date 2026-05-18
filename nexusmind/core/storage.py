"""
本地存储引擎模块

基于JSON文件的本地存储，支持会话、知识条目、配置的CRUD操作，
提供自动备份机制。
"""

import json
import os
import shutil
import copy
from typing import Any, Dict, List, Optional, Tuple

from nexusmind.core.utils import (
    ensure_directory,
    generate_id,
    get_timestamp,
    safe_json_dumps,
)


class Storage:
    """本地JSON文件存储引擎。

    提供基于JSON文件的持久化存储，支持集合（类似数据库表）的概念，
    每个集合对应一个JSON文件，支持CRUD操作和自动备份。

    Attributes:
        data_dir: 数据存储目录路径。
        backup_dir: 备份目录路径。
        _cache: 数据缓存字典。
        _backup_count: 最大备份数量。
    """

    def __init__(
        self,
        data_dir: str,
        backup_count: int = 5,
        auto_backup: bool = True,
    ) -> None:
        """初始化存储引擎。

        Args:
            data_dir: 数据存储目录路径。
            backup_count: 最大备份数量。
            auto_backup: 是否启用自动备份。
        """
        self.data_dir = os.path.expanduser(data_dir)
        self.backup_dir = os.path.join(self.data_dir, "backups")
        self._backup_count = backup_count
        self._auto_backup = auto_backup
        self._cache: Dict[str, Dict[str, Dict[str, Any]]] = {}
        ensure_directory(self.data_dir)
        ensure_directory(self.backup_dir)

    def _get_collection_path(self, collection: str) -> str:
        """获取集合文件路径。

        Args:
            collection: 集合名称。

        Returns:
            集合文件的完整路径。
        """
        return os.path.join(self.data_dir, f"{collection}.json")

    def _load_collection(self, collection: str) -> Dict[str, Dict[str, Any]]:
        """从文件加载集合数据。

        Args:
            collection: 集合名称。

        Returns:
            集合数据字典（key为记录ID，value为记录内容）。
        """
        if collection in self._cache:
            return self._cache[collection]

        filepath = self._get_collection_path(collection)
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self._cache[collection] = data
                    return data
            except (json.JSONDecodeError, IOError, OSError):
                pass

        self._cache[collection] = {}
        return self._cache[collection]

    def _save_collection(self, collection: str) -> bool:
        """保存集合数据到文件。

        Args:
            collection: 集合名称。

        Returns:
            保存成功返回True，失败返回False。
        """
        if collection not in self._cache:
            return True

        filepath = self._get_collection_path(collection)
        try:
            if self._auto_backup and os.path.exists(filepath):
                self._backup_file(filepath)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(
                    self._cache[collection], f, indent=2, ensure_ascii=False
                )
            return True
        except (IOError, OSError, PermissionError):
            return False

    def _backup_file(self, filepath: str) -> Optional[str]:
        """创建文件备份。

        Args:
            filepath: 要备份的文件路径。

        Returns:
            备份文件路径，失败返回None。
        """
        try:
            ensure_directory(self.backup_dir)
            basename = os.path.basename(filepath)
            timestamp = get_timestamp().replace(" ", "_").replace(":", "-")
            backup_name = f"{basename}.{timestamp}.bak"
            backup_path = os.path.join(self.backup_dir, backup_name)
            shutil.copy2(filepath, backup_path)
            self._cleanup_backups(basename)
            return backup_path
        except (IOError, OSError, PermissionError):
            return None

    def _cleanup_backups(self, basename: str) -> None:
        """清理过多的备份文件，保留最新的N个。

        Args:
            basename: 原始文件名。
        """
        try:
            pattern = f"{basename}."
            backups = sorted(
                [
                    f
                    for f in os.listdir(self.backup_dir)
                    if f.startswith(pattern) and f.endswith(".bak")
                ]
            )
            while len(backups) > self._backup_count:
                old_backup = backups.pop(0)
                old_path = os.path.join(self.backup_dir, old_backup)
                try:
                    os.remove(old_path)
                except OSError:
                    pass
        except OSError:
            pass

    def create(
        self, collection: str, record: Dict[str, Any], record_id: Optional[str] = None
    ) -> Optional[str]:
        """在集合中创建新记录。

        Args:
            collection: 集合名称。
            record: 记录数据。
            record_id: 自定义记录ID。为None时自动生成。

        Returns:
            记录ID，失败返回None。
        """
        if record_id is None:
            record_id = generate_id(collection[:3])

        data = self._load_collection(collection)
        record["_id"] = record_id
        record["_created_at"] = get_timestamp()
        record["_updated_at"] = get_timestamp()
        data[record_id] = record
        if self._save_collection(collection):
            return record_id
        data.pop(record_id, None)
        return None

    def read(
        self, collection: str, record_id: str
    ) -> Optional[Dict[str, Any]]:
        """从集合中读取记录。

        Args:
            collection: 集合名称。
            record_id: 记录ID。

        Returns:
            记录数据字典，不存在返回None。
        """
        data = self._load_collection(collection)
        record = data.get(record_id)
        if record:
            return copy.deepcopy(record)
        return None

    def update(
        self, collection: str, record_id: str, updates: Dict[str, Any]
    ) -> bool:
        """更新集合中的记录。

        Args:
            collection: 集合名称。
            record_id: 记录ID。
            updates: 要更新的字段。

        Returns:
            更新成功返回True，记录不存在或失败返回False。
        """
        data = self._load_collection(collection)
        if record_id not in data:
            return False

        for key, value in updates.items():
            if key.startswith("_"):
                continue
            data[record_id][key] = value
        data[record_id]["_updated_at"] = get_timestamp()
        return self._save_collection(collection)

    def delete(self, collection: str, record_id: str) -> bool:
        """从集合中删除记录。

        Args:
            collection: 集合名称。
            record_id: 记录ID。

        Returns:
            删除成功返回True，记录不存在返回False。
        """
        data = self._load_collection(collection)
        if record_id not in data:
            return False

        del data[record_id]
        return self._save_collection(collection)

    def list_all(
        self,
        collection: str,
        sort_by: Optional[str] = None,
        reverse: bool = False,
        limit: int = 0,
    ) -> List[Dict[str, Any]]:
        """列出集合中的所有记录。

        Args:
            collection: 集合名称。
            sort_by: 排序字段名。
            reverse: 是否倒序排列。
            limit: 最大返回数量，0表示不限制。

        Returns:
            记录列表。
        """
        data = self._load_collection(collection)
        records = list(data.values())

        if sort_by:
            records.sort(
                key=lambda r: r.get(sort_by, ""),
                reverse=reverse,
            )

        if limit > 0:
            records = records[:limit]

        return [copy.deepcopy(r) for r in records]

    def find(
        self,
        collection: str,
        criteria: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """根据条件查询记录。

        Args:
            collection: 集合名称。
            criteria: 查询条件字典，所有条件为AND关系。

        Returns:
            匹配的记录列表。
        """
        data = self._load_collection(collection)
        results = []

        for record in data.values():
            match = True
            for key, value in criteria.items():
                if key not in record or record[key] != value:
                    match = False
                    break
            if match:
                results.append(copy.deepcopy(record))

        return results

    def count(self, collection: str) -> int:
        """获取集合中的记录数量。

        Args:
            collection: 集合名称。

        Returns:
            记录数量。
        """
        data = self._load_collection(collection)
        return len(data)

    def exists(self, collection: str, record_id: str) -> bool:
        """检查记录是否存在。

        Args:
            collection: 集合名称。
            record_id: 记录ID。

        Returns:
            存在返回True，否则返回False。
        """
        data = self._load_collection(collection)
        return record_id in data

    def clear(self, collection: str) -> bool:
        """清空集合中的所有记录。

        Args:
            collection: 集合名称。

        Returns:
            清空成功返回True，失败返回False。
        """
        self._cache[collection] = {}
        filepath = self._get_collection_path(collection)
        if os.path.exists(filepath):
            if self._auto_backup:
                self._backup_file(filepath)
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump({}, f)
                return True
            except (IOError, OSError):
                return False
        return True

    def list_collections(self) -> List[str]:
        """列出所有集合名称。

        Returns:
            集合名称列表。
        """
        collections = []
        try:
            for filename in os.listdir(self.data_dir):
                if filename.endswith(".json"):
                    collections.append(filename[:-5])
        except OSError:
            pass
        return sorted(collections)

    def export_collection(self, collection: str, filepath: str) -> bool:
        """导出集合数据到文件。

        Args:
            collection: 集合名称。
            filepath: 导出文件路径。

        Returns:
            导出成功返回True，失败返回False。
        """
        data = self._load_collection(collection)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except (IOError, OSError, PermissionError):
            return False

    def import_collection(
        self, collection: str, filepath: str, overwrite: bool = False
    ) -> bool:
        """从文件导入数据到集合。

        Args:
            collection: 集合名称。
            filepath: 导入文件路径。
            overwrite: 是否覆盖已有数据。

        Returns:
            导入成功返回True，失败返回False。
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return False

            existing = self._load_collection(collection)
            if overwrite:
                existing = {}
            existing.update(data)
            self._cache[collection] = existing
            return self._save_collection(collection)
        except (json.JSONDecodeError, IOError, OSError, PermissionError):
            return False

    def flush(self) -> None:
        """将所有缓存数据写入磁盘。"""
        for collection in list(self._cache.keys()):
            self._save_collection(collection)
