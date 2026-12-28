import pandas as pd
import streamlit as st

from data_service import (
    load_candidates,
    load_quotes,
    clear_public_cache,
)


# ============================================================
# 一、基础设置
# ============================================================

WATCHLIST = {
    "000725": "京东方A",
    "600487": "亨通光电",
}

MAIN_PREFIXES = (
    "000",
    "001",
    "002",
    "003",
    "600",
    "601",
    "603",
    "605",
)

st.set_page_config(
    page_title="牛股雷达",
    page_icon="📈",
    layout="wide",
)

st.title("📈 牛股雷达")
st.caption(
    "沪深主板强势股追踪｜公开只读版｜数据来自 Supabase"
)


# ============================================================
# 二、手动刷新云端数据
# ============================================================

st.sidebar.subheader("数据管理")

if st.sidebar.button(
    "🔄 手动读取云端最新数据",
    use_container_width=True
):
    clear_public_cache()

    st.cache_data.clear()

    st.rerun()

st.sidebar.caption(
    "正常情况下，云端数据缓存24小时。"
)

st.sidebar.caption(
    "点击上方按钮可立即重新读取 Supabase。"
)


# ============================================================
# 三、读取云端数据
# ============================================================

try:
    with st.spinner("正在读取云端数据……"):
        quotes = load_quotes()
        candidates = load_candidates()

except Exception as exc:
    st.error(f"云端数据读取失败：{exc}")

    st.info(
        "请检查 Streamlit Cloud Secrets、"
        "Supabase URL / anon key，以及 Supabase RLS 只读策略。"
    )

    st.stop()


if quotes.empty and candidates.empty:
    st.warning("云端数据库暂时没有可展示的数据。")
    st.stop()


# ============================================================
# 四、数据清洗
# ============================================================

def filter_main_board(df):
    """
    仅保留沪深主板。
    排除创业板、科创板、北交所等。
    """

    if df.empty:
        return df.copy()

    x = df.copy()

    x["code"] = (
        x["code"]
        .astype(str)
        .str.zfill(6)
    )

    x["name"] = (
        x["name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    x = x[
        x["code"].str.startswith(MAIN_PREFIXES)
    ].copy()

    # 排除 ST / *ST 股票
    x = x[
        ~x["name"].str.upper().str.contains(
            r"\*?ST",
            regex=True,
            na=False
        )
    ].copy()

    return x


quotes = filter_main_board(quotes)
candidates = filter_main_board(candidates)


# ============================================================
# 五、基础工具函数
# ============================================================

def show_pct(value):
    if pd.isna(value):
        return "—"

    return f"{value:.2f}%"


def show_price(value):
    if pd.isna(value):
        return "暂无行情"

    return f"{value:.2f}"


def format_date(value):
    if pd.isna(value):
        return "—"

    return pd.to_datetime(value).strftime("%Y-%m-%d")


def with_indicators(df):
    """计算均线、成交量均线、量比和回撤。"""

    x = df.sort_values("trade_date").copy()

    for n in (5, 10, 20, 60):
        x[f"MA{n}"] = (
            x["close"]
            .rolling(n, min_periods=n)
            .mean()
        )

    x["VOL_MA5"] = (
        x["volume"]
        .rolling(5, min_periods=5)
        .mean()
    )

    x["VOL_RATIO_5"] = (
        x["volume"]
        / x["VOL_MA5"].replace(0, float("nan"))
    )

    x["HIGH_20"] = (
        x["close"]
        .rolling(20, min_periods=1)
        .max()
    )

    x["DRAWDOWN_20"] = (
        x["close"] / x["HIGH_20"] - 1
    ) * 100

    return x


# ============================================================
# 六、候选股与上榜日行情合并
# ============================================================

def merge_candidate_quotes(candidate_df, quote_df):
    """
    按股票代码 + 交易日期匹配上榜当天行情。

    只匹配同一天的行情。
    如果当天没有行情，显示暂无行情。
    不使用其他日期的股价代替。
    """

    if candidate_df.empty:
        return pd.DataFrame()

    if quote_df.empty:
        result = candidate_df.copy()

        result["close"] = float("nan")
        result["pct_chg"] = float("nan")
        result["volume"] = float("nan")

        return result

    quote_columns = [
        "code",
        "trade_date",
        "close",
        "pct_chg",
        "volume",
    ]

    q = quote_df[
        quote_columns
    ].copy()

    q = q.rename(
        columns={
            "close": "listing_close",
            "pct_chg": "market_pct_chg",
            "volume": "listing_volume",
        }
    )

    result = candidate_df.merge(
        q,
        on=["code", "trade_date"],
        how="left",
    )

    return result


candidate_details = merge_candidate_quotes(
    candidates,
    quotes
)


# ============================================================
# 七、计算最近N个交易日的候选股统计
# ============================================================

def get_recent_trading_dates(candidate_df, n):
    """
    按候选名单中实际存在的交易日期计算最近N个交易日。
    不是自然日。
    """

    if candidate_df.empty:
        return []

    dates = sorted(
        candidate_df["trade_date"]
        .dropna()
        .unique(),
        reverse=True
    )

    return dates[:n]


def build_recent_stats(candidate_df, quote_df, n):
    """
    统计最近N个候选名单交易日内的股票表现。
    """

    if candidate_df.empty:
        return pd.DataFrame(), []

    recent_dates = get_recent_trading_dates(
        candidate_df,
        n
    )

    if not recent_dates:
        return pd.DataFrame(), []

    recent = candidate_df[
        candidate_df["trade_date"].isin(recent_dates)
    ].copy()

    detail = merge_candidate_quotes(
        recent,
        quote_df
    )

    stats = (
        detail.groupby(
            ["code", "name"],
            dropna=False
        )
        .agg(
            区间上榜次数=("trade_date", "nunique"),
            平均上榜涨幅=("uploaded_pct", "mean"),
            最高上榜涨幅=("uploaded_pct", "max"),
            最近上榜日期=("trade_date", "max"),
            最近上榜涨幅=("uploaded_pct", "last"),
        )
        .reset_index()
    )

    # 最近上榜当天的收盘价
    latest_detail = (
        detail.sort_values("trade_date")
        .drop_duplicates(
            subset=["code"],
            keep="last"
        )
    )

    latest_detail = latest_detail[
        ["code", "listing_close"]
    ]

    stats = stats.merge(
        latest_detail,
        on="code",
        how="left"
    )

    stats["平均上榜涨幅"] = (
        stats["平均上榜涨幅"].round(2)
    )

    stats["最高上榜涨幅"] = (
        stats["最高上榜涨幅"].round(2)
    )

    stats["最近上榜涨幅"] = (
        stats["最近上榜涨幅"].round(2)
    )

    # 近期活跃优先：
    # 1. 上榜次数多
    # 2. 最近上榜日期新
    # 3. 最近上榜涨幅高
    stats = stats.sort_values(
        [
            "区间上榜次数",
            "最近上榜日期",
            "最近上榜涨幅",
        ],
        ascending=[
            False,
            False,
            False,
        ]
    ).reset_index(drop=True)

    return stats, recent_dates


# ============================================================
# 八、股票详情展示
# ============================================================

def show_stock_detail(code, name):
    """展示单只股票的历史行情和上榜记录。"""

    st.subheader(
        f"{name}（{code}）"
    )

    sdf = quotes[
        quotes["code"] == code
    ].sort_values("trade_date").copy()

    if sdf.empty:
        st.warning("云端暂时没有这只股票的行情记录。")
    else:
        x = with_indicators(sdf)
        latest = x.iloc[-1]

        a, b, c, d = st.columns(4)

        a.metric(
            "最新收盘价",
            show_price(latest["close"])
        )

        b.metric(
            "当日涨跌幅",
            show_pct(latest["pct_chg"])
        )

        c.metric(
            "5日均量量比",
            (
                f"{latest['VOL_RATIO_5']:.2f}"
                if pd.notna(latest["VOL_RATIO_5"])
                else "数据不足"
            )
        )

        d.metric(
            "20日高点回撤",
            show_pct(latest["DRAWDOWN_20"])
        )

        st.caption(
            f"最新行情日期：{format_date(latest['trade_date'])}"
        )

        st.markdown("#### 收盘价与均线")

        st.line_chart(
            x.set_index("trade_date")[
                [
                    "close",
                    "MA5",
                    "MA10",
                    "MA20",
                    "MA60",
                ]
            ].tail(120)
        )

        st.markdown("#### 成交量与5日均量")

        st.line_chart(
            x.set_index("trade_date")[
                [
                    "volume",
                    "VOL_MA5",
                ]
            ].tail(60)
        )

        st.markdown("#### 近20日回撤")

        st.line_chart(
            x.set_index("trade_date")[
                ["DRAWDOWN_20"]
            ].tail(60)
        )

        st.markdown("#### 历史行情")

        history = sdf.sort_values(
            "trade_date",
            ascending=False
        ).copy()

        history["交易日期"] = (
            history["trade_date"].dt.strftime("%Y-%m-%d")
        )

        history["收盘价"] = history["close"].round(2)
        history["涨跌幅"] = history["pct_chg"].round(2)

        st.dataframe(
            history[
                [
                    "交易日期",
                    "open",
                    "high",
                    "low",
                    "收盘价",
                    "涨跌幅",
                    "volume",
                    "amount",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    # 历史上榜记录
    stock_candidates = candidate_details[
        candidate_details["code"] == code
    ].copy()

    st.markdown("#### 历史上榜记录")

    if stock_candidates.empty:
        st.info("这只股票暂无历史上榜记录。")

    else:
        stock_candidates = stock_candidates.sort_values(
            "trade_date",
            ascending=False
        )

        stock_candidates["上榜日期"] = (
            stock_candidates["trade_date"].dt.strftime("%Y-%m-%d")
        )

        stock_candidates["上榜涨幅"] = (
            stock_candidates["uploaded_pct"].map(show_pct)
        )

        stock_candidates["上榜收盘价"] = (
            stock_candidates["listing_close"].map(show_price)
        )

        st.dataframe(
            stock_candidates[
                [
                    "上榜日期",
                    "上榜涨幅",
                    "上榜收盘价",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.caption(
        "均线、量比和回撤是历史数据指标，不构成未来走势预测或买卖保证。"
    )


# ============================================================
# 九、页面导航
# ============================================================

page = st.sidebar.radio(
    "查看内容",
    [
        "总览",
        "强势股筛选",
        "候选股上榜记录",
        "个股详情",
        "固定观察股",
    ],
)


# ============================================================
# 十、总览
# ============================================================

if page == "总览":

    st.subheader("数据库概况")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "候选股记录",
        f"{len(candidates):,}"
    )

    c2.metric(
        "候选股票数",
        (
            f"{candidates['code'].nunique():,}"
            if not candidates.empty
            else "0"
        )
    )

    c3.metric(
        "行情记录",
        f"{len(quotes):,}"
    )

    date_count = (
        quotes["trade_date"].nunique()
        if not quotes.empty
        else 0
    )

    c4.metric(
        "行情交易日",
        f"{date_count:,}"
    )

    latest_candidate_date = (
        candidates["trade_date"].max()
        if not candidates.empty
        else None
    )

    latest_quote_date = (
        quotes["trade_date"].max()
        if not quotes.empty
        else None
    )

    st.write(
        "最近候选名单日期：",
        format_date(latest_candidate_date)
    )

    st.write(
        "最近行情日期：",
        format_date(latest_quote_date)
    )

    st.divider()

    st.subheader("最近5个候选名单交易日")

    if not candidates.empty:

        recent = (
            candidates.groupby("trade_date")
            .agg(
                候选记录数=("code", "size"),
                股票数量=("code", "nunique"),
            )
            .reset_index()
            .sort_values(
                "trade_date",
                ascending=False
            )
            .head(5)
        )

        recent["交易日期"] = (
            recent["trade_date"].dt.strftime("%Y-%m-%d")
        )

        st.dataframe(
            recent[
                [
                    "交易日期",
                    "候选记录数",
                    "股票数量",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("暂无候选股记录。")

    st.divider()

    st.subheader("最近一次上榜股票")

    if not candidates.empty:

        latest_date = candidates["trade_date"].max()

        latest = candidate_details[
            candidate_details["trade_date"] == latest_date
        ].copy()

        latest = latest.sort_values(
            "uploaded_pct",
            ascending=False
        )

        latest["上榜日期"] = (
            latest["trade_date"].dt.strftime("%Y-%m-%d")
        )

        latest["上榜涨幅"] = (
            latest["uploaded_pct"].map(show_pct)
        )

        latest["上榜收盘价"] = (
            latest["listing_close"].map(show_price)
        )

        st.dataframe(
            latest[
                [
                    "上榜日期",
                    "code",
                    "name",
                    "上榜涨幅",
                    "上榜收盘价",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.caption(
        "公开版仅展示数据，不提供上传、行情更新、编辑或删除功能。"
    )


# ============================================================
# 十一、强势股筛选
# ============================================================

elif page == "强势股筛选":

    st.subheader("近期强势股筛选")

    st.write(
        "根据最近实际存在的候选名单交易日统计，"
        "筛选近期至少上榜一次的股票。"
    )

    period = st.radio(
        "统计周期",
        [5, 10, 20, 30],
        horizontal=True,
        format_func=lambda x: f"最近{x}个交易日",
    )

    stats, recent_dates = build_recent_stats(
        candidates,
        quotes,
        period
    )

    if stats.empty:

        st.info("当前没有符合条件的候选股数据。")

    else:

        st.caption(
            f"统计区间："
            f"{format_date(recent_dates[-1])} 至 "
            f"{format_date(recent_dates[0])}"
        )

        st.caption(
            f"区间内共有 {len(stats)} 只股票上榜。"
        )

        st.markdown("#### 近期活跃股票排名")

        display = stats.copy()

        display["最近上榜日期"] = (
            display["最近上榜日期"].dt.strftime("%Y-%m-%d")
        )

        display["最近上榜收盘价"] = (
            display["listing_close"].map(show_price)
        )

        st.dataframe(
            display[
                [
                    "code",
                    "name",
                    "区间上榜次数",
                    "平均上榜涨幅",
                    "最高上榜涨幅",
                    "最近上榜日期",
                    "最近上榜涨幅",
                    "最近上榜收盘价",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        st.markdown("#### 查看某只股票的上榜详情")

        options = {
            f"{r['name']}（{r['code']}）": r["code"]
            for _, r in stats.iterrows()
        }

        selected = st.selectbox(
            "选择股票",
            list(options.keys()),
            key="recent_stock_detail",
        )

        selected_code = options[selected]

        selected_name = stats.loc[
            stats["code"] == selected_code,
            "name"
        ].iloc[0]

        stock_rows = candidate_details[
            (candidate_details["code"] == selected_code)
            & (
                candidate_details["trade_date"].isin(recent_dates)
            )
        ].copy()

        stock_rows = stock_rows.sort_values(
            "trade_date",
            ascending=False
        )

        stock_rows["上榜日期"] = (
            stock_rows["trade_date"].dt.strftime("%Y-%m-%d")
        )

        stock_rows["上榜涨幅"] = (
            stock_rows["uploaded_pct"].map(show_pct)
        )

        stock_rows["上榜收盘价"] = (
            stock_rows["listing_close"].map(show_price)
        )

        st.write(
            f"**{selected_name}（{selected_code}）**"
        )

        st.dataframe(
            stock_rows[
                [
                    "上榜日期",
                    "上榜涨幅",
                    "上榜收盘价",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# 十二、候选股上榜记录
# ============================================================

elif page == "候选股上榜记录":

    st.subheader("候选股完整上榜记录")

    if candidate_details.empty:

        st.info("暂无候选股记录。")

    else:

        all_dates = sorted(
            candidates["trade_date"]
            .dropna()
            .unique(),
            reverse=True
        )

        date_options = [
            "全部日期"
        ] + [
            pd.Timestamp(d).strftime("%Y-%m-%d")
            for d in all_dates
        ]

        selected_date = st.selectbox(
            "按上榜日期筛选",
            date_options,
        )

        display = candidate_details.copy()

        if selected_date != "全部日期":

            selected_dt = pd.to_datetime(
                selected_date
            )

            display = display[
                display["trade_date"] == selected_dt
            ].copy()

        display = display.sort_values(
            ["trade_date", "uploaded_pct"],
            ascending=[False, False]
        )

        display["上榜日期"] = (
            display["trade_date"].dt.strftime("%Y-%m-%d")
        )

        display["上榜涨幅"] = (
            display["uploaded_pct"].map(show_pct)
        )

        display["上榜收盘价"] = (
            display["listing_close"].map(show_price)
        )

        st.dataframe(
            display[
                [
                    "上榜日期",
                    "code",
                    "name",
                    "上榜涨幅",
                    "上榜收盘价",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.caption(
            "上榜收盘价只匹配同一交易日的行情。"
            "如果当天没有对应行情记录，将显示“暂无行情”。"
        )


# ============================================================
# 十三、个股详情
# ============================================================

elif page == "个股详情":

    st.subheader("个股详情")

    if quotes.empty:

        st.info("暂无行情数据。")

    else:

        names = (
            quotes[
                ["code", "name"]
            ]
            .drop_duplicates()
            .sort_values("code")
        )

        options = {
            f"{r['name'] or '未命名'}（{r['code']}）": r["code"]
            for _, r in names.iterrows()
        }

        selected_label = st.selectbox(
            "搜索或选择股票",
            list(options.keys()),
        )

        selected_code = options[selected_label]

        selected_name = names.loc[
            names["code"] == selected_code,
            "name"
        ].iloc[0]

        show_stock_detail(
            selected_code,
            selected_name
        )


# ============================================================
# 十四、固定观察股
# ============================================================

elif page == "固定观察股":

    st.subheader("固定观察股")

    for code, name in WATCHLIST.items():

        sdf = (
            quotes[
                quotes["code"] == code
            ]
            .sort_values("trade_date")
            if not quotes.empty
            else pd.DataFrame()
        )

        with st.container(border=True):

            st.markdown(
                f"**{name}（{code}）**"
            )

            if sdf.empty:

                st.info(
                    "云端暂时没有这只股票的行情记录。"
                )

                continue

            latest = sdf.iloc[-1]

            a, b, c, d = st.columns(4)

            a.metric(
                "最新收盘价",
                show_price(latest["close"])
            )

            b.metric(
                "当日涨跌幅",
                show_pct(latest["pct_chg"])
            )

            c.metric(
                "成交量",
                (
                    f"{latest['volume']:,.0f}"
                    if pd.notna(latest["volume"])
                    else "—"
                )
            )

            d.metric(
                "行情日期",
                format_date(latest["trade_date"])
            )

            chart = with_indicators(sdf).set_index(
                "trade_date"
            )

            st.line_chart(
                chart[
                    [
                        "close",
                        "MA5",
                        "MA10",
                        "MA20",
                        "MA60",
                    ]
                ].tail(120)
            )

            st.markdown("#### 历史上榜情况")

            stock_candidates = candidate_details[
                candidate_details["code"] == code
            ].copy()

            if stock_candidates.empty:

                st.info("这只股票暂无上榜记录。")

            else:

                stock_candidates = stock_candidates.sort_values(
                    "trade_date",
                    ascending=False
                )

                stock_candidates["上榜日期"] = (
                    stock_candidates["trade_date"]
                    .dt.strftime("%Y-%m-%d")
                )

                stock_candidates["上榜涨幅"] = (
                    stock_candidates["uploaded_pct"].map(show_pct)
                )

                stock_candidates["上榜收盘价"] = (
                    stock_candidates["listing_close"].map(show_price)
                )

                st.dataframe(
                    stock_candidates[
                        [
                            "上榜日期",
                            "上榜涨幅",
                            "上榜收盘价",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )


# ============================================================
# 十五、页脚
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "访问权限：公开只读"
)

st.sidebar.caption(
    "云端数据缓存：24小时"
)

st.sidebar.caption(
    "可手动点击按钮读取最新数据"
)

st.sidebar.caption(
    "数据仅供研究参考，不构成投资建议。"
)