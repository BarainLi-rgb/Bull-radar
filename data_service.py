"""
牛股雷达 - Supabase 公开只读数据服务

公开端只使用 anon / publishable key。
禁止在公开端使用 service_role / secret key。

数据缓存：
- 云端行情：24小时
- 云端候选股：24小时
- 手动刷新时清除数据缓存
"""

import os
import pandas as pd
import streamlit as st
from supabase import create_client


QUOTE_COLUMNS = (
    "code,trade_date,name,open,high,low,close,pct_chg,"
    "volume,amount,turnover,vol_ratio"
)

CANDIDATE_COLUMNS = (
    "trade_date,code,name,uploaded_pct"
)

# 24小时缓存
CACHE_SECONDS = 24 * 60 * 60


def _setting(name, default=None):
    """优先读取 Streamlit Secrets，其次读取环境变量。"""

    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = default

    if value is None:
        value = os.getenv(name, default)

    return value


@st.cache_resource
def get_supabase_client():
    """创建 Supabase 连接。"""

    url = _setting("SUPABASE_URL")
    key = _setting("SUPABASE_ANON_KEY")

    if not url or not key:
        raise RuntimeError(
            "缺少 Supabase 配置。请在 Streamlit Cloud 的 Secrets 中设置："
            "SUPABASE_URL 和 SUPABASE_ANON_KEY。"
        )

    if "service_role" in str(key).lower():
        raise RuntimeError(
            "公开网站禁止使用 service_role / secret key，"
            "请改用 anon / publishable key。"
        )

    return create_client(url, key)


def _read_all(table_name, columns, page_size=1000):
    """分批读取 Supabase 表中的全部记录。"""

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


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_quotes():
    """读取行情数据，缓存24小时。"""

    rows = _read_all(
        "daily_quotes",
        QUOTE_COLUMNS
    )

    df = pd.DataFrame(rows)

    if df.empty:
        return pd.DataFrame(
            columns=QUOTE_COLUMNS.split(",")
        )

    df["code"] = (
        df["code"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )

    df["trade_date"] = pd.to_datetime(
        df["trade_date"],
        errors="coerce"
    ).dt.normalize()

    numeric_columns = [
        "open",
        "high",
        "low",
        "close",
        "pct_chg",
        "volume",
        "amount",
        "turnover",
        "vol_ratio",
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    df = df.dropna(
        subset=["code", "trade_date"]
    )

    return (
        df.sort_values(["code", "trade_date"])
        .drop_duplicates(
            subset=["code", "trade_date"],
            keep="last"
        )
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def load_candidates():
    """读取候选股数据，缓存24小时。"""

    rows = _read_all(
        "candidate_uploads",
        CANDIDATE_COLUMNS
    )

    df = pd.DataFrame(rows)

    if df.empty:
        return pd.DataFrame(
            columns=CANDIDATE_COLUMNS.split(",")
        )

    df["code"] = (
        df["code"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )

    df["trade_date"] = pd.to_datetime(
        df["trade_date"],
        errors="coerce"
    ).dt.normalize()

    df["uploaded_pct"] = pd.to_numeric(
        df["uploaded_pct"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["code", "trade_date"]
    )

    # 严格只保留涨幅大于5%的记录
    df = df[df["uploaded_pct"] > 5].copy()

    return (
        df.sort_values(
            ["trade_date", "uploaded_pct"],
            ascending=[False, False]
        )
        .drop_duplicates(
            subset=["trade_date", "code"],
            keep="last"
        )
        .reset_index(drop=True)
    )


def clear_public_cache():
    """
    清除公开端数据缓存。
    下一次调用 load_quotes / load_candidates 时重新读取云端。
    """

    load_quotes.clear()
    load_candidates.clear()