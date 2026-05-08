from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Optional

import diskcache

from ..config import CACHE_DIR, CACHE_TTL_METADATA


class CacheManager:
    """基于 diskcache 的持久化缓存管理器"""

    def __init__(
        self,
        cache_dir: Path = CACHE_DIR,
        default_ttl: int = CACHE_TTL_METADATA,
    ) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._cache = diskcache.Cache(str(cache_dir))
        self._default_ttl = default_ttl

    def _make_key(self, query: str, variables: dict) -> str:
        """基于查询和变量生成确定性缓存键"""
        content = query + json.dumps(variables, sort_keys=True, default=str)
        return hashlib.sha256(content.encode()).hexdigest()

    def get(self, query: str, variables: dict) -> Optional[Any]:
        """获取缓存数据，过期返回 None"""
        key = self._make_key(query, variables)
        return self._cache.get(key)

    def set(self, query: str, variables: dict, data: Any, ttl: Optional[int] = None) -> None:
        """写入缓存"""
        key = self._make_key(query, variables)
        self._cache.set(key, data, expire=ttl or self._default_ttl)

    def invalidate_report(self, code: str) -> None:
        """清除指定战报的所有缓存"""
        # 遍历所有键，删除包含战报代码的条目
        to_delete = []
        for key in self._cache:
            try:
                value = self._cache.get(key)
                if value and isinstance(value, dict) and code in str(value):
                    to_delete.append(key)
            except Exception:
                pass
        for key in to_delete:
            del self._cache[key]

    def clear(self) -> None:
        """清除所有缓存"""
        self._cache.clear()

    def stats(self) -> dict:
        """获取缓存统计"""
        return {
            "entries": len(self._cache),
            "size_bytes": self._cache.volume(),
            "size_mb": round(self._cache.volume() / (1024 * 1024), 1),
        }
