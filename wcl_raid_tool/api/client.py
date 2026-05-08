from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import httpx

from ..cache.manager import CacheManager
from ..config import WCL_API_URL, CACHE_TTL_EVENTS, CACHE_TTL_METADATA, EVENTS_PAGE_SIZE
from ..models import (
    Ability,
    Actor,
    BuffEvent,
    DamageEvent,
    DeathEvent,
    Fight,
    HealingEvent,
    InterruptEvent,
    Report,
    Zone,
)
from ..utils import safe_get
from .auth import WCLAuth
from . import queries


class WCLClient:
    """WCL GraphQL API 客户端"""

    def __init__(self, auth: WCLAuth, cache: Optional[CacheManager] = None) -> None:
        self._auth = auth
        self._cache = cache or CacheManager()
        self._client = httpx.Client(timeout=httpx.Timeout(60.0))

    def close(self) -> None:
        self._client.close()

    # ── 公开接口 ─────────────────────────────────────────────

    def get_report(self, code: str) -> Report:
        """获取战报元数据（战斗列表、角色列表）"""
        variables = {"code": code}
        data = self._cached_execute(queries.REPORT_QUERY, variables, ttl=CACHE_TTL_METADATA)
        report_data = safe_get(data, "reportData", "report")
        if not report_data:
            raise WCLAPIError(f"找不到战报: {code}")
        return self._parse_report(report_data)

    def get_damage_events(
        self, code: str, fight: Fight,
        source_id: Optional[int] = None,
        target_id: Optional[int] = None,
        ability_id: Optional[int] = None,
    ) -> List[DamageEvent]:
        """获取伤害事件"""
        raw = self._paginate_events(
            queries.DAMAGE_EVENTS_QUERY, code, fight,
            source_id=source_id, target_id=target_id, ability_id=ability_id,
        )
        return [self._parse_damage_event(e) for e in raw]

    def get_healing_events(
        self, code: str, fight: Fight,
        source_id: Optional[int] = None,
        target_id: Optional[int] = None,
        ability_id: Optional[int] = None,
    ) -> List[HealingEvent]:
        """获取治疗事件"""
        raw = self._paginate_events(
            queries.HEALING_EVENTS_QUERY, code, fight,
            source_id=source_id, target_id=target_id, ability_id=ability_id,
        )
        return [self._parse_healing_event(e) for e in raw]

    def get_buff_events(
        self, code: str, fight: Fight,
        source_id: Optional[int] = None,
        target_id: Optional[int] = None,
        ability_id: Optional[int] = None,
    ) -> List[BuffEvent]:
        """获取 Buff 事件"""
        raw = self._paginate_events(
            queries.BUFF_EVENTS_QUERY, code, fight,
            source_id=source_id, target_id=target_id, ability_id=ability_id,
        )
        return [self._parse_buff_event(e) for e in raw]

    def get_death_events(
        self, code: str, fight: Fight,
        source_id: Optional[int] = None,
        target_id: Optional[int] = None,
    ) -> List[DeathEvent]:
        """获取死亡事件"""
        raw = self._paginate_events(
            queries.DEATH_EVENTS_QUERY, code, fight,
            source_id=source_id, target_id=target_id,
        )
        return [self._parse_death_event(e) for e in raw]

    def get_interrupt_events(
        self, code: str, fight: Fight,
        source_id: Optional[int] = None,
        target_id: Optional[int] = None,
        ability_id: Optional[int] = None,
    ) -> List[InterruptEvent]:
        """获取打断事件"""
        raw = self._paginate_events(
            queries.INTERRUPT_EVENTS_QUERY, code, fight,
            source_id=source_id, target_id=target_id, ability_id=ability_id,
        )
        return [self._parse_interrupt_event(e) for e in raw]

    # ── 内部方法 ─────────────────────────────────────────────

    def _cached_execute(
        self, query: str, variables: dict,
        ttl: int = CACHE_TTL_METADATA,
    ) -> dict:
        """带缓存的 API 调用"""
        cached = self._cache.get(query, variables)
        if cached is not None:
            return cached
        result = self._execute(query, variables)
        self._cache.set(query, variables, result, ttl=ttl)
        return result

    def _execute(self, query: str, variables: dict) -> dict:
        """执行一次 GraphQL 请求"""
        token = self._auth.get_access_token()
        resp = self._client.post(
            WCL_API_URL,
            json={"query": query, "variables": variables},
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

        if resp.status_code == 401:
            self._auth._refresh_token()
            token = self._auth.get_access_token()
            resp = self._client.post(
                WCL_API_URL,
                json={"query": query, "variables": variables},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )

        if resp.status_code == 429:
            raise WCLAPIError("API 请求过于频繁（429），请稍后重试")

        if resp.status_code != 200:
            raise WCLAPIError(f"API 请求失败 (HTTP {resp.status_code}): {resp.text[:500]}")

        body = resp.json()
        if "errors" in body:
            msgs = "; ".join(e.get("message", "unknown") for e in body["errors"])
            raise WCLAPIError(f"GraphQL 错误: {msgs}")

        return body.get("data", {})

    def _paginate_events(
        self, query: str, code: str, fight: Fight, **filters
    ) -> List[dict]:
        """分页获取战斗事件"""
        variables: Dict[str, Any] = {
            "code": code,
            "startTime": fight.start_time,
            "endTime": fight.end_time,
            **{k: v for k, v in filters.items() if v is not None},
            "limit": EVENTS_PAGE_SIZE,
        }

        all_events: List[dict] = []
        current_start = variables["startTime"]

        while current_start < variables["endTime"]:
            variables["startTime"] = current_start
            data = self._cached_execute(query, variables.copy(), ttl=CACHE_TTL_EVENTS)

            events_data = safe_get(data, "reportData", "report", "events")
            if not events_data:
                break

            page_events = events_data.get("data", [])
            all_events.extend(page_events)

            next_page = events_data.get("nextPageTimestamp")
            if not next_page or next_page >= variables["endTime"]:
                break
            current_start = next_page
            time.sleep(0.1)

        return all_events

    # ── 解析方法 ─────────────────────────────────────────────

    def _parse_report(self, data: dict) -> Report:
        zone = None
        if "zone" in data and data["zone"]:
            zone = Zone(id=data["zone"]["id"], name=data["zone"]["name"])

        fights = []
        for f in data.get("fights", []) or []:
            fights.append(Fight(
                id=f["id"],
                name=f.get("name", f"Fight {f['id']}"),
                start_time=f["startTime"],
                end_time=f["endTime"],
                kill=f.get("kill", False),
                boss_percentage=f.get("bossPercentage"),
                difficulty=f.get("difficulty"),
                encounter_id=f.get("encounterID"),
            ))

        actors = []
        if "masterData" in data and data["masterData"]:
            for a in data["masterData"].get("actors", []) or []:
                actors.append(Actor(
                    id=a["id"],
                    name=a["name"],
                    type=a.get("type", "Unknown"),
                    server=a.get("server"),
                    sub_type=a.get("subType"),
                ))

        return Report(
            code=data["code"],
            title=data.get("title", ""),
            start_time=data.get("startTime", 0),
            end_time=data.get("endTime", 0),
            zone=zone,
            fights=fights,
            actors=actors,
        )

    @staticmethod
    def _parse_ability(raw: dict) -> Optional[Ability]:
        if not raw:
            return None
        return Ability(
            id=raw.get("id", 0),
            name=raw.get("name", "Unknown"),
            game_id=raw.get("gameID"),
        )

    @staticmethod
    def _parse_damage_event(raw: dict) -> DamageEvent:
        return DamageEvent(
            timestamp=raw.get("timestamp", 0),
            source_id=raw.get("sourceID", 0),
            target_id=raw.get("targetID", 0),
            ability=WCLClient._parse_ability(raw.get("ability")),
            amount=raw.get("amount", 0),
            hit_type=raw.get("hitType"),
            tick=raw.get("tick"),
            critical=raw.get("critical"),
            absorbed=raw.get("absorbed"),
            mitigated=raw.get("mitigated"),
        )

    @staticmethod
    def _parse_healing_event(raw: dict) -> HealingEvent:
        return HealingEvent(
            timestamp=raw.get("timestamp", 0),
            source_id=raw.get("sourceID", 0),
            target_id=raw.get("targetID", 0),
            ability=WCLClient._parse_ability(raw.get("ability")),
            amount=raw.get("amount", 0),
            overheal=raw.get("overheal"),
            tick=raw.get("tick"),
            critical=raw.get("critical"),
            absorbed=raw.get("absorbed"),
        )

    @staticmethod
    def _parse_buff_event(raw: dict) -> BuffEvent:
        return BuffEvent(
            timestamp=raw.get("timestamp", 0),
            type=raw.get("type", ""),
            source_id=raw.get("sourceID", 0),
            target_id=raw.get("targetID", 0),
            ability=WCLClient._parse_ability(raw.get("ability")),
            ability_game_id=raw.get("abilityGameID"),
            stack=raw.get("stack"),
            target_instance=raw.get("targetInstance"),
        )

    @staticmethod
    def _parse_death_event(raw: dict) -> DeathEvent:
        return DeathEvent(
            timestamp=raw.get("timestamp", 0),
            source_id=raw.get("sourceID", 0),
            target_id=raw.get("targetID", 0),
            ability=WCLClient._parse_ability(raw.get("ability")),
            killing_blow=raw.get("killingBlow", False),
        )

    @staticmethod
    def _parse_interrupt_event(raw: dict) -> InterruptEvent:
        return InterruptEvent(
            timestamp=raw.get("timestamp", 0),
            source_id=raw.get("sourceID", 0),
            target_id=raw.get("targetID", 0),
            ability=WCLClient._parse_ability(raw.get("ability")),
        )


class WCLAPIError(Exception):
    """WCL API 调用错误"""
