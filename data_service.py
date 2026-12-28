"""
牛股雷达 - Supabase 只读数据服务
公开网站只使用 anon/publishable key；不要在这里放 service_role/secret key。
"""
import os
import streamlit as st
import pandas as pd
from supabase import create_client

QUOTE_COLUMNS = (
    "code,trade_date,name,open,high,low,close,pct_chg,"
    "volume,amount,turnover,vol_ratio"
)
CANDIDATE_COLUMNS = "trade_date,code,name,uploaded_pct"


def _setting(name, default=None):
    value = st.secrets.get(name, default)
    if value is None:
        value = os.getenv(name, default)
    return value


@st.cache_resource
def get_supabase_client():
    url = _setting("SUPABASE_URL")
    key = _setting("SUPABASE_ANON_KEY")
    if not url or not key:
        raise RuntimeError(
            "缺少 Supabase 配置。请在 Streamlit Cloud 的 Secrets 中设置 "
            "SUPABASE_URL 和 SUPABASE_ANON_KEY。"
        )
    if "service_role" in key.lower():
        raise RuntimeError("公开网站禁止使用 service_role/secret key，请改用 anon/publishable key。")
    return create_client(url, key)


def _read_all(table_name, columns, page_size=1000):
    client = get_supabase_client()
    rows = []
    start = 0
    while True:
        response = (
            client.table(table_name)
            .select(columns)
            .range(start, start + page_size - 1)
            .execute()
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            break
        start += page_size
    return rows


@st.cache_data(ttl=300, show_spinner=False)
def load_quotes():
    rows = _read_all("daily_quotes", QUOTE_COLUMNS)
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=QUOTE_COLUMNS.split(","))
    df["code"] = df["code"].astype(str).str.zfill(6)
    df["trade_date"] = pd.to_datetime(df["trade_date"], errors="coerce")
    for col in ("open", "high", "low", "close", "pct_chg", "volume",
                "amount", "turnover", "vol_ratio"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.sort_values(["code", "trade_date"]).reset_index(drop=True)


@st.cache_data(ttl=300, show_spinner=False)
def load_candidates():
    rows = _read_all("candidate_uploads", CANDIDATE_COLUMNS)
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=CANDIDATE_COLUMNS.split(","))
    df["code"] = df["code"].astype(str).str.zfill(6)
    df["trade_date"] = pd.to_datetime(df["trade_date"], errors="coerce")
    df["uploaded_pct"] = pd.to_numeric(df["uploaded_pct"], errors="coerce")
    # source_file 不向公众端读取或展示
    return df.sort_values(["trade_date", "uploaded_pct"], ascending=[False, False]).reset_index(drop=True)


def clear_public_cache():
    load_quotes.clear()
    load_candidates.clear()
