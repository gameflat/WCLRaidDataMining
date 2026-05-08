"""Streamlit 会话状态管理中心"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import streamlit as st

from .api.auth import WCLAuth
from .api.client import WCLClient
from .models import Fight, Report


class SessionKeys:
    AUTH = "wcl_auth"
    CLIENT = "wcl_client"
    REPORT = "wcl_report"
    SELECTED_FIGHTS = "wcl_selected_fights"
    SELECTED_PLAYER_ID = "wcl_selected_player_id"
    ANALYSIS_RESULTS = "wcl_analysis_results"


def init_session() -> None:
    """初始化所有会话状态默认值"""
    defaults: Dict[str, Any] = {
        SessionKeys.AUTH: None,
        SessionKeys.CLIENT: None,
        SessionKeys.REPORT: None,
        SessionKeys.SELECTED_FIGHTS: [],
        SessionKeys.SELECTED_PLAYER_ID: None,
        SessionKeys.ANALYSIS_RESULTS: {},
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


def get_auth() -> Optional[WCLAuth]:
    return st.session_state.get(SessionKeys.AUTH)

def set_auth(auth: WCLAuth) -> None:
    st.session_state[SessionKeys.AUTH] = auth
    st.session_state[SessionKeys.CLIENT] = WCLClient(auth)

def get_client() -> Optional[WCLClient]:
    return st.session_state.get(SessionKeys.CLIENT)

def get_report() -> Optional[Report]:
    return st.session_state.get(SessionKeys.REPORT)

def set_report(report: Report) -> None:
    st.session_state[SessionKeys.REPORT] = report

def get_selected_fights() -> List[Fight]:
    return st.session_state.get(SessionKeys.SELECTED_FIGHTS, [])

def set_selected_fights(fights: List[Fight]) -> None:
    st.session_state[SessionKeys.SELECTED_FIGHTS] = fights

def get_selected_player_id() -> Optional[int]:
    return st.session_state.get(SessionKeys.SELECTED_PLAYER_ID)

def set_selected_player_id(pid: int) -> None:
    st.session_state[SessionKeys.SELECTED_PLAYER_ID] = pid

def get_analysis_results() -> dict:
    return st.session_state.get(SessionKeys.ANALYSIS_RESULTS, {})

def set_analysis_result(key: str, value: Any) -> None:
    st.session_state[SessionKeys.ANALYSIS_RESULTS][key] = value

def is_ready() -> bool:
    """检查是否已完成基础设置"""
    return all([
        get_auth() is not None,
        get_report() is not None,
        len(get_selected_fights()) > 0,
        get_selected_player_id() is not None,
    ])
