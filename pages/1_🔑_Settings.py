"""设置页面：API 凭证管理、缓存管理"""

import os

import streamlit as st
from dotenv import load_dotenv

from wcl_raid_tool.api.auth import WCLAuth, WCLAuthError
from wcl_raid_tool.cache.manager import CacheManager
from wcl_raid_tool.session_state import SessionKeys, get_auth, init_session, set_auth

load_dotenv()
init_session()

st.title("🔑 设置")

# ── API 凭证区域 ──────────────────────────────────────────

st.markdown("### WCL API 凭证")

saved_auth = WCLAuth.load()
current_auth = get_auth()

# 检查环境变量
env_client_id = os.getenv("WCL_CLIENT_ID", "")
env_client_secret = os.getenv("WCL_CLIENT_SECRET", "")

if saved_auth and not current_auth:
    try:
        set_auth(saved_auth)
        current_auth = saved_auth
    except Exception:
        pass

if current_auth:
    # 已配置凭证
    st.success(f"已配置凭证 (Client ID: {current_auth.client_id[:8]}...)")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 测试连接", use_container_width=True):
            try:
                ok = current_auth.verify_credentials()
                if ok:
                    st.toast("API 连接正常", icon="✅")
                else:
                    st.toast("API 连接失败，请检查凭证", icon="❌")
            except WCLAuthError as e:
                st.error(f"认证失败: {e}")
    with c2:
        if st.button("🗑 清除凭证", use_container_width=True):
            WCLAuth.delete_saved()
            st.session_state[SessionKeys.AUTH] = None
            st.session_state[SessionKeys.CLIENT] = None
            st.rerun()
else:
    # 未配置凭证
    st.info("请输入 WCL API 凭证。如果没有，请前往 Warcraft Logs 注册一个 API Client。")

    with st.form("credentials_form"):
        default_id = env_client_id or ""
        default_secret = env_client_secret or ""
        client_id = st.text_input(
            "Client ID",
            value=default_id,
            placeholder="从 WCL API Clients 页面获取",
        )
        client_secret = st.text_input(
            "Client Secret",
            value=default_secret,
            type="password",
            placeholder="从 WCL API Clients 页面获取",
        )
        submitted = st.form_submit_button("💾 保存并测试连接", use_container_width=True)

        if submitted:
            if not client_id or not client_secret:
                st.error("请填写 Client ID 和 Client Secret")
            else:
                try:
                    auth = WCLAuth(client_id, client_secret)
                    ok = auth.verify_credentials()
                    if ok:
                        auth.save()
                        set_auth(auth)
                        st.success("凭证有效，已保存！")
                        st.rerun()
                    else:
                        st.error("凭证验证失败，请检查是否正确")
                except WCLAuthError as e:
                    st.error(f"认证失败: {e}")

    st.caption(
        "凭证保存在 `~/.wcl_raid_tool/credentials.json`，"
        "也可以放在项目 `.env` 文件中"
    )

# ── 缓存管理 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("### 📦 缓存管理")

try:
    cache = CacheManager()
    stats = cache.stats()
    c1, c2, c3 = st.columns(3)
    c1.metric("缓存条目", stats["entries"])
    c2.metric("缓存大小", f"{stats['size_mb']} MB")
    c3.metric("缓存目录", "~/.wcl_raid_tool/cache")

    if st.button("🗑 清除所有缓存"):
        cache.clear()
        st.success("缓存已清除！")
        st.rerun()
except Exception:
    st.caption("缓存系统尚未初始化")
