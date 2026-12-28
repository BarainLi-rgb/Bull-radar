import pandas as pd
import streamlit as st

from data_service import load_candidates, load_quotes

WATCHLIST = {"000725": "京东方A", "600487": "亨通光电"}

st.set_page_config(
    page_title="牛股雷达｜公开只读版",
    page_icon="📈",
    layout="wide",
)

st.title("📈 牛股雷达")
st.caption("沪深主板强势股追踪｜公开只读版｜数据来自 Supabase")

try:
    with st.spinner("正在读取云端数据……"):
        quotes = load_quotes()
        candidates = load_candidates()
except Exception as exc:
    st.error(f"云端数据读取失败：{exc}")
    st.info("请检查 Streamlit Cloud Secrets、Supabase URL/anon key，以及 Supabase RLS 只读策略。")
    st.stop()

if quotes.empty and candidates.empty:
    st.warning("云端数据库暂时没有可展示的数据。")
    st.stop()

# 只展示主板股票；公众端不提供任何上传、编辑或删除入口
MAIN_PREFIXES = ("000", "001", "002", "003", "600", "601", "603", "605")
if not candidates.empty:
    candidates = candidates[candidates["code"].str.startswith(MAIN_PREFIXES)].copy()
if not quotes.empty:
    quotes = quotes[quotes["code"].str.startswith(MAIN_PREFIXES)].copy()

page = st.sidebar.radio(
    "查看内容",
    ["总览", "候选股追踪", "固定观察股", "个股技术分析"],
)

def show_pct(value):
    return "—" if pd.isna(value) else f"{value:.2f}%"

def with_indicators(df):
    x = df.sort_values("trade_date").copy()
    for n in (5, 10, 20, 60):
        x[f"MA{n}"] = x["close"].rolling(n, min_periods=n).mean()
    x["VOL_MA5"] = x["volume"].rolling(5, min_periods=5).mean()
    x["VOL_RATIO_5"] = x["volume"] / x["VOL_MA5"].replace(0, pd.NA)
    x["HIGH_20"] = x["close"].rolling(20, min_periods=1).max()
    x["DRAWDOWN_20"] = (x["close"] / x["HIGH_20"] - 1) * 100
    return x

if page == "总览":
    st.subheader("数据库概况")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("候选股记录", f"{len(candidates):,}")
    c2.metric("候选股票数", f"{candidates['code'].nunique():,}" if not candidates.empty else "0")
    c3.metric("行情记录", f"{len(quotes):,}")
    date_count = quotes["trade_date"].nunique() if not quotes.empty else 0
    c4.metric("行情交易日", f"{date_count:,}")

    latest_candidate_date = candidates["trade_date"].max() if not candidates.empty else None
    latest_quote_date = quotes["trade_date"].max() if not quotes.empty else None
    st.write("最近候选名单日期：", latest_candidate_date.strftime("%Y-%m-%d") if pd.notna(latest_candidate_date) else "暂无")
    st.write("最近行情日期：", latest_quote_date.strftime("%Y-%m-%d") if pd.notna(latest_quote_date) else "暂无")

    st.divider()
    st.subheader("最近 5 个交易日候选股数量")
    if not candidates.empty:
        recent = (candidates.groupby("trade_date")
                  .agg(候选记录数=("code", "size"), 股票数量=("code", "nunique"))
                  .reset_index().sort_values("trade_date", ascending=False).head(5))
        recent["交易日期"] = recent["trade_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(recent[["交易日期", "候选记录数", "股票数量"]], use_container_width=True, hide_index=True)
    else:
        st.info("暂无候选股记录。")

    st.caption("公开版仅展示数据，不提供上传、行情更新、编辑或删除功能。")

elif page == "候选股追踪":
    st.subheader("候选股跨日追踪")
    if candidates.empty:
        st.info("暂无候选股数据。")
    else:
        stats = (candidates.groupby(["code", "name"], dropna=False)
                 .agg(出现交易日数=("trade_date", "nunique"),
                      平均入选涨幅=("uploaded_pct", "mean"),
                      最高入选涨幅=("uploaded_pct", "max"),
                      最近入选日期=("trade_date", "max"))
                 .reset_index()
                 .sort_values(["出现交易日数", "最近入选日期"], ascending=[False, False]))
        stats["平均入选涨幅"] = stats["平均入选涨幅"].round(2)
        stats["最高入选涨幅"] = stats["最高入选涨幅"].round(2)
        stats["最近入选日期"] = stats["最近入选日期"].dt.strftime("%Y-%m-%d")
        st.dataframe(stats, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("最近一次入选名单")
        latest_date = candidates["trade_date"].max()
        latest = candidates[candidates["trade_date"] == latest_date].copy()
        latest["涨幅"] = latest["uploaded_pct"].map(show_pct)
        latest["交易日期"] = latest["trade_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(latest[["交易日期", "code", "name", "涨幅"]], use_container_width=True, hide_index=True)

elif page == "固定观察股":
    st.subheader("固定观察股")
    for code, name in WATCHLIST.items():
        sdf = quotes[quotes["code"] == code].sort_values("trade_date") if not quotes.empty else pd.DataFrame()
        with st.container(border=True):
            st.markdown(f"**{name}（{code}）**")
            if sdf.empty:
                st.info("云端暂时没有这只股票的行情记录。")
                continue
            latest = sdf.iloc[-1]
            a, b, c, d = st.columns(4)
            a.metric("最新收盘价", f"{latest['close']:.2f}" if pd.notna(latest["close"]) else "—")
            b.metric("当日涨跌幅", show_pct(latest["pct_chg"]))
            c.metric("成交量", f"{latest['volume']:,.0f}" if pd.notna(latest["volume"]) else "—")
            d.metric("行情日期", latest["trade_date"].strftime("%Y-%m-%d"))
            chart = with_indicators(sdf).set_index("trade_date")
            st.line_chart(chart[["close", "MA5", "MA10", "MA20", "MA60"]].tail(120))

elif page == "个股技术分析":
    st.subheader("个股技术分析")
    if quotes.empty:
        st.info("暂无行情数据。")
    else:
        names = quotes[["code", "name"]].drop_duplicates().sort_values(["code"])
        options = {f"{r.name or '未命名'}（{r.code}）": r.code for r in names.itertuples(index=False)}
        selected_label = st.selectbox("选择股票", list(options.keys()))
        code = options[selected_label]
        sdf = quotes[quotes["code"] == code].sort_values("trade_date")
        x = with_indicators(sdf)
        latest = x.iloc[-1]
        a, b, c, d = st.columns(4)
        a.metric("最新收盘价", f"{latest['close']:.2f}" if pd.notna(latest["close"]) else "—")
        b.metric("当日涨跌幅", show_pct(latest["pct_chg"]))
        c.metric("量比（5日均量）", f"{latest['VOL_RATIO_5']:.2f}" if pd.notna(latest["VOL_RATIO_5"]) else "数据不足")
        d.metric("20日高点回撤", show_pct(latest["DRAWDOWN_20"]))
        st.caption(f"最新行情日期：{latest['trade_date'].strftime('%Y-%m-%d')}")
        st.subheader("收盘价与均线")
        st.line_chart(x.set_index("trade_date")[["close", "MA5", "MA10", "MA20", "MA60"]].tail(120))
        st.subheader("成交量与 5 日均量")
        st.line_chart(x.set_index("trade_date")[["volume", "VOL_MA5"]].tail(60))
        st.subheader("近 20 日回撤")
        st.line_chart(x.set_index("trade_date")[["DRAWDOWN_20"]].tail(60))
        st.caption("均线、量比和回撤是历史数据指标，不构成未来走势预测或买卖保证。")

st.sidebar.divider()
st.sidebar.caption("访问权限：只读")
st.sidebar.caption("数据刷新缓存：约 5 分钟")
