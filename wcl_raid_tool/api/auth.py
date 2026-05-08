from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

import httpx

from ..config import WCL_TOKEN_URL, CREDENTIALS_FILE


class WCLAuth:
    """WCL OAuth 2.0 客户端凭证认证"""

    def __init__(self, client_id: str, client_secret: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self._access_token: Optional[str] = None
        self._expires_at: float = 0.0

    def get_access_token(self) -> str:
        """获取有效的 access token，过期自动刷新"""
        if self._access_token and time.time() < self._expires_at - 60:
            return self._access_token
        self._refresh_token()
        return self._access_token

    def _refresh_token(self) -> None:
        """向 WCL 请求新的 access token"""
        resp = httpx.post(
            WCL_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            timeout=30,
        )
        if resp.status_code != 200:
            raise WCLAuthError(f"获取 access token 失败 (HTTP {resp.status_code}): {resp.text}")

        data = resp.json()
        self._access_token = data["access_token"]
        self._expires_at = time.time() + data.get("expires_in", 86400)

    def verify_credentials(self) -> bool:
        """验证凭证是否有效（检查 token 能否通过 API 认证）"""
        try:
            token = self.get_access_token()
            resp = httpx.get(
                "https://www.warcraftlogs.com/api/v2/client",
                headers={"Authorization": f"Bearer {token}"},
                timeout=15,
            )
            # 401/403 说明 token 无效，其他状态码说明认证通过
            return resp.status_code not in (401, 403)
        except Exception:
            return False

    def save(self) -> None:
        """将凭证保存到本地文件"""
        CREDENTIALS_FILE.parent.mkdir(parents=True, exist_ok=True)
        CREDENTIALS_FILE.write_text(
            json.dumps({
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            })
        )

    @classmethod
    def load(cls) -> Optional[WCLAuth]:
        """从本地文件加载凭证"""
        if not CREDENTIALS_FILE.exists():
            return None
        try:
            data = json.loads(CREDENTIALS_FILE.read_text())
            return cls(
                client_id=data["client_id"],
                client_secret=data["client_secret"],
            )
        except (json.JSONDecodeError, KeyError):
            return None

    @classmethod
    def delete_saved(cls) -> None:
        """删除本地保存的凭证"""
        if CREDENTIALS_FILE.exists():
            CREDENTIALS_FILE.unlink()

    def to_dict(self) -> dict:
        return {
            "client_id": self.client_id,
            "client_secret": "********",
            "authenticated": self.verify_credentials(),
        }


class WCLAuthError(Exception):
    """WCL 认证相关错误"""
