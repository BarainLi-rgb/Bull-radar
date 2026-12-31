
# -*- coding: utf-8 -*-
"""
牛股雷达 V6.0 - Supabase 公开只读数据服务

公开端只展示 observation_pool 中：
    fixed
    official

公开端只使用 anon / publishable key。
禁止使用 service_role / secret key。

缓存：
    有效观察池：5分钟
    行情数据：24小时
    候选上榜数据：24小时

数据安全：
    不删除云端历史数据
    不修改 Supabase 数据
    有效观察池为空时，不回退读取全量数据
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

ACTIVE_COLUMNS = "code,name,status"

# 缓存时间
ACTIVE_CACHE_SECONDS = 5 * 60
DATA_CACHE_SECONDS = 5 * 60

# Supabase 分批查询参数
CODE_BATCH_SIZE = 50
PAGE_SIZE = 1000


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
    """创建公开端 Supabase 连接。"""

    url = _setting("SUPABASE_URL")
    key = _setting("SUPABASE_ANON_KEY")

    if not url or not key:
        raise RuntimeError(
            "缺少 Supabase 配置。请在 Streamlit Cloud Secrets "
            "中设置 SUPABASE_URL 和 SUPABASE_ANON_KEY。"
        )

    key_lower = str(key).lower()

    if "service_role" in key_lower or key_lower.startswith("sb_secret"):
        raise RuntimeError(
            "公开网站禁止使用 service_role / secret key，"
            "请改用 anon / publishable key。"
        )

    return create_client(url, key)


def _normalize_codes(values):
    """统一股票代码格式。"""

    result = []

    for value in values:
        if value is None:
            continue

        code = (
            str(value)
            .strip()
            .replace(".0", "")
            .zfill(6)
        )

        if code and code not in result:
            result.append(code)

    return result


@st.cache_data(
    ttl=ACTIVE_CACHE_SECONDS,
    show_spinner=False
)
def load_active_codes():
    """
    读取当前有效观察池。

    只允许 fixed 和 official。
    不读取 backup / inactive。
    """

    client = get_supabase_client()

    response = (
        client.table("observation_pool")
        .select(ACTIVE_COLUMNS)
        .in_("status", ["fixed", "official"])
        .execute()
    )

    rows = response.data or []

    if not rows:
        return []

    df = pd.DataFrame(rows)

    if df.empty or "code" not in df.columns:
        return []

    # 再做一次客户端状态保护
    df = df[
        df["status"].isin(["fixed", "official"])
    ].copy()

    df["code"] = (
        df["code"]
        .astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )

    df = df[
        df["code"].str.fullmatch(r"\d{6}", na=False)
    ]

    return sorted(df["code"].drop_duplicates().tolist())


def _read_for_codes(
    table_name,
    columns,
    codes,
    page_size=PAGE_SIZE,
    code_batch_size=CODE_BATCH_SIZE
):
    """
    按有效股票代码分批读取云端数据。

    每批股票单独分页，避免：
    1. 读取无效观察股数据；
    2. Supabase 单次返回行数限制；
    3. 空有效名单时意外读取全表。
    """

    if not codes:
        return []

    client = get_supabase_client()

    codes = _normalize_codes(codes)

    if not codes:
        return []

    rows = []

    for code_start in range(
        0,
        len(codes),
        code_batch_size
    ):
        code_batch = codes[
            code_start:code_start + code_batch_size
        ]

        offset = 0

        while True:
            response = (
                client.table(table_name)
                .select(columns)
                .in_("code", code_batch)
                .order("code")
                .order("trade_date")
                .range(
                    offset,
                    offset + page_size - 1
                )
                .execute()
            )

            batch = response.data or []

            rows.extend(batch)

            if len(batch) < page_size:
                break

            offset += page_size

    return rows


def _empty_dataframe(columns):
    return pd.DataFrame(
        columns=columns.split(",")
    )


def _normalize_common(df):
    """统一股票代码和交易日期。"""

    if df.empty:
        return df

    df["code"] = (
        df["code"]
        .astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )

    df["trade_date"] = pd.to_datetime(
        df["trade_date"],
        errors="coerce"
    ).dt.normalize()

    df = df.dropna(
        subset=["code", "trade_date"]
    )

    return df


@st.cache_data(
    ttl=DATA_CACHE_SECONDS,
    show_spinner=False
)
def load_quotes():
    """只读取有效观察股的全部云端行情历史。"""

    active_codes = load_active_codes()

    if not active_codes:
        return _empty_dataframe(QUOTE_COLUMNS)

    rows = _read_for_codes(
        "daily_quotes",
        QUOTE_COLUMNS,
        active_codes
    )

    if not rows:
        return _empty_dataframe(QUOTE_COLUMNS)

    df = pd.DataFrame(rows)

    df = _normalize_common(df)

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

    # 双重过滤：防止云端返回其他状态股票
    df = df[
        df["code"].isin(active_codes)
    ].copy()

    return (
        df.sort_values(
            ["code", "trade_date"]
        )
        .drop_duplicates(
            subset=["code", "trade_date"],
            keep="last"
        )
        .reset_index(drop=True)
    )


@st.cache_data(
    ttl=DATA_CACHE_SECONDS,
    show_spinner=False
)
def load_candidates():
    """只读取有效观察股的历史上榜记录。"""

    active_codes = load_active_codes()

    if not active_codes:
        return _empty_dataframe(CANDIDATE_COLUMNS)

    rows = _read_for_codes(
        "candidate_uploads",
        CANDIDATE_COLUMNS,
        active_codes
    )

    if not rows:
        return _empty_dataframe(CANDIDATE_COLUMNS)

    df = pd.DataFrame(rows)

    df = _normalize_common(df)

    df["uploaded_pct"] = pd.to_numeric(
        df["uploaded_pct"],
        errors="coerce"
    )

    # 只保留有效观察股
    df = df[
        df["code"].isin(active_codes)
    ].copy()

    # 严格只保留涨幅大于5%的记录
    df = df[
        df["uploaded_pct"] > 5
    ].copy()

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


@st.cache_data(
    ttl=DATA_CACHE_SECONDS,
    show_spinner=False
)
def load_predictions():
    """
    只读云端强势股续强概率预测表 strong_stock_predictions。
    表不存在或读取失败时返回空表，不影响公开端其他功能。
    """
    columns = [
        "trade_date",
        "code",
        "name",
        "uploaded_pct",
        "prob",
        "model_version",
    ]
    try:
        client = get_supabase_client()
        rows = []
        batch = 1000
        start = 0
        while True:
            response = (
                client.table("strong_stock_predictions")
                .select(",".join(columns))
                .order("trade_date", desc=False)
                .order("code", desc=False)
                .range(start, start + batch - 1)
                .execute()
            )
            chunk = response.data or []
            if not chunk:
                break
            rows.extend(chunk)
            if len(chunk) < batch:
                break
            start += batch
    except Exception:
        return _empty_dataframe(columns)
    if not rows:
        return _empty_dataframe(columns)

    df = pd.DataFrame(rows)
    for col in columns:
        if col not in df.columns:
            df[col] = None

    df = df[columns]

    if "trade_date" in df.columns:
        df["trade_date"] = pd.to_datetime(
            df["trade_date"],
            errors="coerce"
        ).dt.normalize()

    if "code" in df.columns:
        df["code"] = (
            df["code"]
            .astype(str)
            .str.replace(".0", "", regex=False)
            .str.zfill(6)
        )

    df["uploaded_pct"] = pd.to_numeric(
        df["uploaded_pct"], errors="coerce"
    )
    df["prob"] = pd.to_numeric(
        df["prob"], errors="coerce"
    )

    df = df.dropna(subset=["code", "trade_date"])

    return (
        df.sort_values(["trade_date", "prob"], ascending=[False, False])
        .drop_duplicates(subset=["trade_date", "code"], keep="last")
        .reset_index(drop=True)
    )


def clear_public_cache():
    """
    清除公开端全部数据缓存。
    下一次调用时重新读取 Supabase。
    """

    load_active_codes.clear()
    load_quotes.clear()
    load_candidates.clear()
    load_predictions.clear()
