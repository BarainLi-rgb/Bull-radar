# -*- coding: utf-8 -*-
"""
牛股雷达 V6.0
黑色专业量化交易终端 - 公开只读版

数据来源：Supabase
仅使用 anon / publishable key
不包含任何 service_role 密钥
"""

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import time

from plotly.subplots import make_subplots

from data_service import (
    load_quotes,
    load_candidates,
    load_predictions,
    clear_public_cache,
)

# ============================================================
# 1. 页面配置
# ============================================================

st.set_page_config(
    page_title="牛股雷达 V6.0",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

WATCHLIST = {
    "000725": "京东方A",
    "600487": "亨通光电",
}

MAIN_PREFIXES = (
    "000", "001", "002", "003",
    "600", "601", "603", "605",
)

# ============================================================
# 2. 黑色量化终端主题 V6.0
# ============================================================

st.markdown(
    """
    <style>

    /* 全局背景和字体 */
    .stApp {
        background: #070b12;
        color: #f1f5fb;
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    }

    /* 主页面 */
    .block-container {
        max-width: 1650px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    /* 顶部区域 */
    [data-testid="stHeader"] {
        background: #070b12;
    }

    /* 左侧导航栏 */
    [data-testid="stSidebar"] {
        background: #101927;
        border-right: 1px solid #263a52;
    }

    [data-testid="stSidebar"] * {
        color: #e6edf7;
    }

    /* 导航栏文字 */
    [data-testid="stSidebar"] label {
        color: #ffffff !important;
        font-size: 15px !important;
        font-weight: 600 !important;
    }

    /* 单选导航选项 */
    [data-testid="stSidebar"] [role="radiogroup"] label {
        background: #18263a;
        border: 1px solid #304762;
        border-radius: 9px;
        padding: 10px 12px;
        margin-bottom: 7px;
        transition: all 0.2s ease;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #234365;
        border-color: #45a5ff;
    }

    /* 页面标题 */
    h1, h2, h3, h4 {
        color: #f5f8ff !important;
        font-weight: 750 !important;
    }

    /* 普通文字 */
    p, span, label, li {
        color: #dce6f3;
    }

    /* 次级说明文字 */
    [data-testid="stCaptionContainer"] {
        color: #a9bad0 !important;
    }

    /* 数据指标卡片 */
    [data-testid="stMetric"] {
        background: linear-gradient(
            145deg,
            #17263a,
            #101927
        );
        border: 1px solid #304762;
        padding: 16px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #a9c1dd !important;
        font-size: 14px !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-size: 28px !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricDelta"] {
        color: #ffd166 !important;
    }

    /* 普通按钮 */
    .stButton button {
        background: linear-gradient(
            135deg,
            #1677d2,
            #2455a5
        );
        color: #ffffff !important;
        border: 1px solid #55aaff;
        border-radius: 9px;
        font-weight: 700;
        min-height: 42px;
    }

    .stButton button:hover {
        background: #258de8;
        border-color: #8bc7ff;
        color: #ffffff !important;
    }

    /* 输入框 */
    .stSelectbox label,
    .stRadio label,
    .stTextInput label {
        color: #eaf2ff !important;
        font-weight: 650 !important;
    }

    [data-baseweb="select"] {
        background: #17263a;
    }

    /* 表格 */
    [data-testid="stDataFrame"] {
        border: 1px solid #304762;
        border-radius: 10px;
    }

    /* 页面分隔线 */
    hr {
        border-color: #304158;
    }

    /* 信息提示 */
    [data-testid="stAlert"] {
        background: #15253a;
        border: 1px solid #3c628a;
        color: #ffffff;
    }

    /* 首页标题容器 */
    .hero {
        background: linear-gradient(
            110deg,
            #142b48,
            #101927 65%,
            #172b45
        );
        border: 1px solid #3b5f86;
        padding: 25px 28px;
        border-radius: 16px;
        margin-bottom: 25px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.25);
    }

    .hero-kicker {
        color: #55b8ff !important;
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 3px;
    }

    .hero-title {
        color: #ffffff !important;
        font-size: 38px;
        font-weight: 900;
        margin: 8px 0;
    }

    .hero-sub {
        color: #c1d5ed !important;
        font-size: 15px;
    }

    .section-tag {
        color: #55b8ff !important;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 2px;
        margin-bottom: 5px;
    }
/* =====================================================
   V6.0 表格深色主题
   ===================================================== */

[data-testid="stDataFrame"] {
    background: #101927 !important;
    border: 1px solid #304762 !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}

[data-testid="stDataFrame"] > div {
    background: #101927 !important;
}

[data-testid="stDataFrame"] button {
    color: #E6EDF7 !important;
}

[data-testid="stDataFrame"] * {
    color-scheme: dark;
}
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 3. 基础数据处理函数
# ============================================================

def format_number(value, digits=2):
    try:
        if pd.isna(value):
            return "—"
        return f"{float(value):,.{digits}f}"
    except Exception:
        return "—"


def format_pct(value):
    try:
        if pd.isna(value):
            return "—"
        return f"{float(value):+.2f}%"
    except Exception:
        return "—"


def clean_market_data(df):
    """
    统一股票代码、日期和名称。
    仅保留沪深主板常见代码前缀。
    """

    if df is None:
        return pd.DataFrame()

    if df.empty:
        return df.copy()

    x = df.copy()

    x["code"] = (
        x["code"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )

    if "name" in x.columns:
        x["name"] = (
            x["name"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        x = x[
            ~x["name"].str.upper().str.contains(
                r"\*?ST",
                regex=True,
                na=False,
            )
        ]

    x = x[
        x["code"].str.startswith(MAIN_PREFIXES)
    ]

    if "trade_date" in x.columns:
        x["trade_date"] = pd.to_datetime(
            x["trade_date"],
            errors="coerce",
        ).dt.normalize()

    return x.reset_index(drop=True)


# ============================================================
# 4. 技术指标
# ============================================================

def calculate_indicators(df):
    """
    计算均线、成交量均线、涨幅和回撤。
    """

    if df is None or df.empty:
        return pd.DataFrame()

    x = df.copy()

    x = x.sort_values("trade_date").reset_index(drop=True)

    for column in [
        "open", "high", "low", "close",
        "pct_chg", "volume", "amount",
    ]:
        if column in x.columns:
            x[column] = pd.to_numeric(
                x[column],
                errors="coerce",
            )

    for period in [5, 10, 20, 60]:
        x[f"MA{period}"] = (
            x["close"]
            .rolling(period, min_periods=period)
            .mean()
        )

    x["VOL_MA5"] = (
        x["volume"]
        .rolling(5, min_periods=1)
        .mean()
    )

    x["VOL_RATIO_5"] = (
        x["volume"]
        / x["VOL_MA5"].replace(0, float("nan"))
    )

    x["HIGH20"] = (
        x["high"]
        .rolling(20, min_periods=1)
        .max()
    )

    x["DD20"] = (
        x["close"] / x["HIGH20"] - 1
    ) * 100

    x["RET5"] = (
        x["close"].pct_change(5) * 100
    )

    x["RET10"] = (
        x["close"].pct_change(10) * 100
    )

    x["RET20"] = (
        x["close"].pct_change(20) * 100
    )

    return x


# ============================================================
# 5. 技术观察分
# ============================================================

def calculate_technical_score(df):
    """
    透明规则评分，不是机器学习概率。
    """

    if df is None or len(df) < 2:
        return 0

    row = df.iloc[-1]

    score = 0

    for ma in ["MA5", "MA10", "MA20", "MA60"]:
        value = row.get(ma)

        if pd.notna(value) and row["close"] > value:
            score += 15

    if (
        pd.notna(row.get("VOL_RATIO_5"))
        and row["VOL_RATIO_5"] >= 1.2
    ):
        score += 10

    if (
        pd.notna(row.get("RET5"))
        and row["RET5"] > 0
    ):
        score += 10

    if (
        pd.notna(row.get("DD20"))
        and row["DD20"] > -8
    ):
        score += 10

    return min(score, 100)
# ============================================================
# 6. 专业K线图
# ============================================================

def create_stock_chart(df, title="股票走势", n_bars=None):
    """
    上方：日K线及均线
    下方：成交量及成交量MA5

    n_bars: 显示最近 N 根 K 线；None 表示默认最多 160 根。
    """

    if df is None or df.empty:
        return None

    if n_bars is None:
        x = df.tail(160).copy()
    else:
        x = df.tail(max(1, int(n_bars))).copy()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        row_heights=[0.72, 0.28],
    )

    # 日K线
    fig.add_trace(
        go.Candlestick(
            x=x["trade_date"],
            open=x["open"],
            high=x["high"],
            low=x["low"],
            close=x["close"],
            name="日K",
            increasing_line_color="#ef5350",
            decreasing_line_color="#26a69a",
            increasing_fillcolor="#ef5350",
            decreasing_fillcolor="#26a69a",
        ),
        row=1,
        col=1,
    )

    # 均线
    ma_colors = {
        "MA5": "#f5c451",
        "MA10": "#4da3ff",
        "MA20": "#b58cff",
        "MA60": "#e6edf7",
    }

    for ma, color in ma_colors.items():

        if ma not in x.columns:
            continue

        fig.add_trace(
            go.Scatter(
                x=x["trade_date"],
                y=x[ma],
                name=ma,
                mode="lines",
                line=dict(
                    width=1.4,
                    color=color,
                ),
            ),
            row=1,
            col=1,
        )

    # 成交量颜色
    volume_colors = [
        "#ef5350" if close >= open_price else "#26a69a"
        for open_price, close
        in zip(x["open"], x["close"])
    ]

    # 成交量柱
    fig.add_trace(
        go.Bar(
            x=x["trade_date"],
            y=x["volume"],
            name="成交量",
            marker_color=volume_colors,
            opacity=0.85,
        ),
        row=2,
        col=1,
    )

    # 成交量均线
    fig.add_trace(
        go.Scatter(
            x=x["trade_date"],
            y=x["VOL_MA5"],
            name="成交量MA5",
            mode="lines",
            line=dict(
                color="#f5c451",
                width=1.2,
            ),
        ),
        row=2,
        col=1,
    )

    fig.update_layout(
        title=dict(
            text=title,
            font=dict(
                size=18,
                color="#eaf1fb",
            ),
        ),
        height=680,
        template="plotly_dark",
        paper_bgcolor="#0b111b",
        plot_bgcolor="#0b111b",
        font=dict(color="#c5d2e2"),
        margin=dict(
            l=15,
            r=15,
            t=60,
            b=20,
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            y=1.03,
            x=0,
        ),
        xaxis_rangeslider_visible=False,
    )

    # 隐藏非交易日（周末+节假日），让 K 线连续
    try:
        _dates = pd.to_datetime(x["trade_date"])
        _min_date = _dates.min()
        _max_date = _dates.max()
        _all_days = pd.date_range(_min_date, _max_date, freq="D")
        _trading_days = set(_dates.dt.normalize())
        _non_trading = [
            d.strftime("%Y-%m-%d")
            for d in _all_days
            if d.normalize() not in _trading_days
        ]
        _rangebreaks = [dict(values=_non_trading)] if _non_trading else []
    except Exception:
        _rangebreaks = []

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#1d2a3b",
        zerolinecolor="#1d2a3b",
        rangebreaks=_rangebreaks,
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#1d2a3b",
        zerolinecolor="#1d2a3b",
    )

    return fig


def _build_kline_animation_html(df, title="股价走势", max_bars=160):
    """生成自动循环播放的 K 线 + 成交量 HTML 字符串（Canvas 2D 逐帧绘制）。"""
    if df is None or df.empty:
        return None

    x = df.tail(max_bars).copy().reset_index(drop=True)
    if x.empty:
        return None

    def _safe_num_list(series):
        return [None if pd.isna(v) else float(v) for v in series.tolist()]

    dates = [str(d) for d in x["trade_date"].tolist()]
    opens = _safe_num_list(x["open"])
    highs = _safe_num_list(x["high"])
    lows = _safe_num_list(x["low"])
    closes = _safe_num_list(x["close"])
    volumes = [0.0 if pd.isna(v) else float(v) for v in x["volume"].tolist()]

    mas = []
    for ma_col, color in [("MA5", "#f5c451"), ("MA10", "#4da3ff"), ("MA20", "#b58cff")]:
        if ma_col in x.columns:
            values = [None if pd.isna(v) else float(v) for v in x[ma_col].tolist()]
            mas.append({"name": ma_col, "color": color, "values": values})

    vol_ma5 = []
    if "VOL_MA5" in x.columns:
        vol_ma5 = [None if pd.isna(v) else float(v) for v in x["VOL_MA5"].tolist()]

    import json
    data_json = json.dumps({
        "dates": dates,
        "opens": opens,
        "highs": highs,
        "lows": lows,
        "closes": closes,
        "volumes": volumes,
        "vol_ma5": vol_ma5,
        "mas": mas,
        "title": title,
    })

    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body { margin: 0; padding: 0; background: #0b111b; font-family: sans-serif; }
  #controls {
    display: flex; align-items: center; gap: 6px;
    padding: 6px 60px 0 60px;
  }
  #controls span { color: #8294aa; font-size: 12px; margin-right: 4px; }
  .spd-btn {
    background: #1a2a40; color: #c5d2e2; border: 1px solid #2c4a6e;
    padding: 3px 10px; border-radius: 4px; cursor: pointer;
    font-size: 12px; transition: all 0.15s;
  }
  .spd-btn:hover { background: #26405e; color: #fff; }
  .spd-btn.active { background: #258DE8; color: #fff; border-color: #258DE8; }
  #chart { display: block; width: 100%; height: 560px; }
</style>
</head>
<body>
<div id="controls">
  <span>播放速度:</span>
  <button class="spd-btn" data-speed="0.5">0.5x</button>
  <button class="spd-btn" data-speed="1">1x</button>
  <button class="spd-btn active" data-speed="2">2x</button>
  <button class="spd-btn" data-speed="4">4x</button>
  <button class="spd-btn" data-speed="8">8x</button>
</div>
<canvas id="chart"></canvas>
<script>
const D = __DATA__;
const total = D.dates.length;

const canvas = document.getElementById('chart');
const ctx = canvas.getContext('2d');
const DPR = window.devicePixelRatio || 1;

const rect = canvas.getBoundingClientRect();
const W = Math.max(600, Math.round(rect.width || 1200));
const H = 560;

canvas.width = W * DPR;
canvas.height = H * DPR;
canvas.style.width = W + 'px';
canvas.style.height = H + 'px';
ctx.scale(DPR, DPR);

const pad = {l: 60, r: 20, t: 44, b: 32};
const plotW = W - pad.l - pad.r;
const plotH = H - pad.t - pad.b;
const priceH = plotH * 0.72;
const volH = plotH * 0.28 - 10;
const priceTop = pad.t;
const priceBot = pad.t + priceH;
const volTop = priceBot + 10;
const volBot = pad.t + plotH;

function cleanNums(arr) {
  return arr.filter(v => v != null);
}

const lows_clean = cleanNums(D.lows);
const highs_clean = cleanNums(D.highs);
const vols_clean = cleanNums(D.volumes);

const priceMinRaw = lows_clean.length ? Math.min.apply(null, lows_clean) : 0;
const priceMaxRaw = highs_clean.length ? Math.max.apply(null, highs_clean) : 1;
const pricePad = (priceMaxRaw - priceMinRaw) * 0.05 || priceMaxRaw * 0.05 || 0.1;
const priceMin = priceMinRaw - pricePad;
const priceMax = priceMaxRaw + pricePad;

const volMaxRaw = vols_clean.length ? Math.max.apply(null, vols_clean) : 1;
const volMax = volMaxRaw > 0 ? volMaxRaw * 1.05 : 1;

const barStep = plotW / total;
const barW = Math.max(2, barStep * 0.65);

function xAt(i) { return pad.l + i * barStep + barStep / 2; }
function yPrice(p) { return priceBot - (p - priceMin) / (priceMax - priceMin) * priceH; }
function yVol(v) { return volBot - (v / volMax) * volH; }

const BASE_DURATION = 9000;
let speedMultiplier = 2;  // 默认 2 倍速
let TOTAL_DURATION = BASE_DURATION / speedMultiplier;
const HOLD_START_MS = 1200;
const HOLD_END_MS = 1500;

// 速度按钮绑定
document.querySelectorAll('.spd-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.spd-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    speedMultiplier = parseFloat(btn.dataset.speed);
    const oldDuration = TOTAL_DURATION;
    TOTAL_DURATION = BASE_DURATION / speedMultiplier;
    // 保持当前进度比例不变，重新算 phaseStart
    if (phase === 'playing') {
      const ratio = progress / total;
      phaseStart = performance.now() - ratio * TOTAL_DURATION;
    }
  });
});
let progress = 0;
let phase = 'start';
let phaseStart = 0;

function draw() {
  ctx.fillStyle = '#0b111b';
  ctx.fillRect(0, 0, W, H);

  ctx.fillStyle = '#eaf1fb';
  ctx.font = 'bold 18px sans-serif';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillText(D.title, pad.l, 22);

  drawLegend();

  // 价格网格
  ctx.strokeStyle = '#1d2a3b';
  ctx.lineWidth = 0.5;
  ctx.font = '11px sans-serif';
  ctx.textAlign = 'right';
  ctx.fillStyle = '#8294aa';
  ctx.textBaseline = 'middle';
  const priceTicks = 5;
  for (let i = 0; i <= priceTicks; i++) {
    const y = priceTop + (priceH / priceTicks) * i;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
    const v = priceMax - (priceMax - priceMin) * (i / priceTicks);
    ctx.fillText(v.toFixed(2), pad.l - 8, y);
  }

  // 成交量网格
  const volTicks = 2;
  for (let i = 0; i <= volTicks; i++) {
    const y = volTop + (volH / volTicks) * i;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
    const v = volMax - (volMax / volTicks) * i;
    ctx.fillText(formatVol(v), pad.l - 8, y);
  }

  // X 轴标签
  ctx.textAlign = 'center';
  ctx.fillStyle = '#8294aa';
  const labelStep = Math.max(1, Math.floor(total / 8));
  for (let i = 0; i < total; i += labelStep) {
    const lbl = String(D.dates[i]).slice(5, 10);
    ctx.fillText(lbl, xAt(i), H - pad.b + 12);
  }

  const n = Math.min(total, Math.floor(progress) + 1);

  // K 线
  for (let i = 0; i < n; i++) {
    const o = D.opens[i], h = D.highs[i], l = D.lows[i], c = D.closes[i];
    if (o == null || c == null) continue;
    const up = c >= o;
    const color = up ? '#ef5350' : '#26a69a';
    const cx = xAt(i);

    if (h != null && l != null) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(cx, yPrice(h));
      ctx.lineTo(cx, yPrice(l));
      ctx.stroke();
    }

    const top = yPrice(Math.max(o, c));
    const bot = yPrice(Math.min(o, c));
    const bodyH = Math.max(1, bot - top);
    ctx.fillStyle = color;
    ctx.fillRect(cx - barW / 2, top, barW, bodyH);
  }

  // 均线
  for (const ma of D.mas) {
    ctx.strokeStyle = ma.color;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    let started = false;
    for (let i = 0; i < n; i++) {
      const v = ma.values[i];
      if (v == null) continue;
      const x = xAt(i), y = yPrice(v);
      if (!started) { ctx.moveTo(x, y); started = true; }
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }

  // 成交量柱
  for (let i = 0; i < n; i++) {
    const v = D.volumes[i];
    if (v == null || v === 0) continue;
    const c = D.closes[i], o = D.opens[i];
    const up = c != null && o != null && c >= o;
    ctx.fillStyle = up ? 'rgba(239,83,80,0.85)' : 'rgba(38,166,154,0.85)';
    const y = yVol(v);
    ctx.fillRect(xAt(i) - barW / 2, y, barW, volBot - y);
  }

  // 成交量均线
  if (D.vol_ma5 && D.vol_ma5.length > 0) {
    ctx.strokeStyle = '#f5c451';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    let started = false;
    for (let i = 0; i < n; i++) {
      const v = D.vol_ma5[i];
      if (v == null) continue;
      const x = xAt(i), y = yVol(v);
      if (!started) { ctx.moveTo(x, y); started = true; }
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
}

function drawLegend() {
  const items = [
    {label: '日K', color: '#ef5350', fill: true},
    {label: 'MA5', color: '#f5c451'},
    {label: 'MA10', color: '#4da3ff'},
    {label: 'MA20', color: '#b58cff'},
    {label: '成交量', color: '#26a69a', fill: true},
    {label: '成交量MA5', color: '#f5c451'},
  ];
  ctx.font = '12px sans-serif';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  let x = pad.l;
  const y = 40;
  for (const it of items) {
    if (it.fill) {
      ctx.fillStyle = it.color;
      ctx.fillRect(x, y - 5, 12, 10);
    } else {
      ctx.strokeStyle = it.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 12, y);
      ctx.stroke();
    }
    x += 16;
    ctx.fillStyle = '#c5d2e2';
    ctx.fillText(it.label, x, y);
    x += ctx.measureText(it.label).width + 16;
  }
}

function formatVol(v) {
  if (v >= 1e8) return (v / 1e8).toFixed(1) + '亿';
  if (v >= 1e4) return (v / 1e4).toFixed(1) + '万';
  return Math.round(v).toString();
}

function frame(ts) {
  if (phase === 'start') {
    progress = total;
    draw();
    if (!phaseStart) phaseStart = ts;
    if (ts - phaseStart > HOLD_START_MS) {
      phase = 'playing';
      phaseStart = ts;
      progress = 0;
    }
  } else if (phase === 'playing') {
    const elapsed = ts - phaseStart;
    progress = Math.min(total, (elapsed / TOTAL_DURATION) * total);
    draw();
    if (progress >= total) {
      phase = 'end';
      phaseStart = ts;
    }
  } else if (phase === 'end') {
    progress = total;
    draw();
    if (ts - phaseStart > HOLD_END_MS) {
      phase = 'playing';
      phaseStart = ts;
      progress = 0;
    }
  }
  requestAnimationFrame(frame);
}

requestAnimationFrame(frame);
</script>
</body>
</html>"""

    return html.replace("__DATA__", data_json)


def render_stock_chart_with_playback(df, title="股票走势", key_prefix="chart"):
    """
    股价 K线 + 成交量自动循环播放（Canvas 2D 逐帧绘制，流畅不闪）。
    """
    if df is None or df.empty:
        return

    html_str = _build_kline_animation_html(df, title)
    if html_str is None:
        return

    import streamlit.components.v1 as _st_components
    _st_components.html(html_str, height=620, scrolling=False)


# ============================================================
# 7. 合并候选名单和行情
# ============================================================

def merge_candidate_quotes(candidates, quotes):

    if candidates is None or candidates.empty:
        return pd.DataFrame()

    if quotes is None or quotes.empty:
        result = candidates.copy()
        result["listing_close"] = float("nan")
        return result

    quote_columns = quotes[
        [
            "code",
            "trade_date",
            "close",
        ]
    ].copy()

    quote_columns = quote_columns.rename(
        columns={
            "close": "listing_close",
        }
    )

    result = candidates.merge(
        quote_columns,
        on=["code", "trade_date"],
        how="left",
    )

    return result


# ============================================================
# 8. 读取云端数据
# ============================================================

@st.cache_data(ttl=24 * 60 * 60, show_spinner=False)
def load_public_data():

    with st.spinner("正在读取 Supabase 云端数据…"):

        quotes = load_quotes()

        candidates = load_candidates()

        predictions = load_predictions()

    quotes = clean_market_data(quotes)

    candidates = clean_market_data(candidates)

    if not quotes.empty:

        quotes = quotes.sort_values(
            ["code", "trade_date"]
        ).reset_index(drop=True)

    if not candidates.empty:

        candidates = candidates.sort_values(
            ["trade_date", "uploaded_pct"],
            ascending=[False, False],
        ).reset_index(drop=True)

    candidate_details = merge_candidate_quotes(
        candidates,
        quotes,
    )

    return quotes, candidates, candidate_details, predictions


# ============================================================
# 9. 页面顶部标题 V6.0
# ============================================================

def render_hero():

    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker">
                A-SHARE QUANTITATIVE RESEARCH
            </div>
            <div class="hero-title">
                牛股雷达
                <span style="color:#55b8ff;">V6.0</span>
            </div>
            <div class="hero-sub">
                沪深主板强势股追踪
                &nbsp;·&nbsp;
                历史行情分析
                &nbsp;·&nbsp;
                量价趋势监控
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
# ============================================================
# 10. 数据日期辅助函数
# ============================================================

def get_latest_date(df):

    if df is None or df.empty:
        return None

    dates = df["trade_date"].dropna()

    if dates.empty:
        return None

    return dates.max()


def get_stock_history(quotes, code):

    if quotes is None or quotes.empty:
        return pd.DataFrame()

    result = quotes[
        quotes["code"].astype(str) == str(code)
    ].copy()

    if result.empty:
        return result

    return calculate_indicators(result)
# ============================================================
# 11. 市场总览页面
# ============================================================

def page_market_overview(
    quotes,
    candidates,
    candidate_details,
    predictions=None,
):

    st.markdown(
        '<div class="section-tag">MARKET OVERVIEW</div>',
        unsafe_allow_html=True,
    )

    st.subheader("市场数据概览")

    latest_quote_date = get_latest_date(quotes)

    latest_candidate_date = get_latest_date(
        candidates
    )

    quote_count = (
        len(quotes)
        if not quotes.empty
        else 0
    )

    stock_count = (
        quotes["code"].nunique()
        if not quotes.empty
        else 0
    )

    trading_days = (
        quotes["trade_date"].nunique()
        if not quotes.empty
        else 0
    )

    latest_candidate_count = 0

    if (
        latest_candidate_date is not None
        and not candidates.empty
    ):

        latest_candidate_count = int(
            (
                candidates["trade_date"]
                == latest_candidate_date
            ).sum()
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "行情记录",
        f"{quote_count:,}",
    )

    c2.metric(
        "历史追踪股票",
        f"{stock_count:,}",
    )

    c3.metric(
        "行情覆盖交易日",
        f"{trading_days:,}",
    )

    c4.metric(
        "最近上榜股票",
        f"{latest_candidate_count:,}",
    )

    if latest_quote_date is not None:

        st.caption(
            "最新行情日期："
            + latest_quote_date.strftime("%Y-%m-%d")
        )

    if latest_candidate_date is not None:

        st.caption(
            "最近上榜日期："
            + latest_candidate_date.strftime("%Y-%m-%d")
        )

    st.divider()

    left, right = st.columns(
        [1.25, 1]
    )

    # 最近上榜股票
    with left:

        st.subheader("最近一次上榜股票")

        if latest_candidate_date is None:

            st.info("目前没有候选名单数据。")

        else:

            latest = candidate_details[
                candidate_details["trade_date"]
                == latest_candidate_date
            ].copy()

            latest = latest.sort_values(
                "uploaded_pct",
                ascending=False,
            ).head(30)

            display = latest[
                [
                    "code",
                    "name",
                    "uploaded_pct",
                    "listing_close",
                ]
            ].copy()

            display["code"] = display["code"].astype(str).str.zfill(6)

            if predictions is not None and not predictions.empty:
                _pred_latest = predictions[
                    predictions["trade_date"].astype(str).str[:10]
                    == str(latest_candidate_date)[:10]
                ].copy()
                if not _pred_latest.empty:
                    _pred_latest["code"] = _pred_latest["code"].astype(str).str.zfill(6)
                    _pred_latest = (
                        _pred_latest[["code", "prob"]]
                        .drop_duplicates("code", keep="last")
                    )
                    display = display.merge(
                        _pred_latest,
                        on="code",
                        how="left",
                    )
                else:
                    display["prob"] = None
            else:
                display["prob"] = None

            display["续强概率%"] = display["prob"].apply(
                lambda x: round(float(x) * 100, 2)
                if pd.notna(x)
                else "-"
            )
            display = display.drop(columns=["prob"])

            display = display.rename(
                columns={
                    "code": "股票代码",
                    "name": "股票名称",
                    "uploaded_pct": "上榜涨幅%",
                    "listing_close": "当日收盘价",
                }
            )

            st.dataframe(
                display,
                use_container_width=True,
                hide_index=True,
            )

    # 历史上榜活跃度
    with right:

        st.subheader("历史上榜活跃度 TOP 10")

        if candidates.empty:

            st.info("暂无历史上榜记录。")

        else:

            active = (
                candidates
                .groupby(["code", "name"])
                .agg(
                    上榜次数=(
                        "trade_date",
                        "nunique",
                    ),
                    最近上榜日期=(
                        "trade_date",
                        "max",
                    ),
                    平均上榜涨幅=(
                        "uploaded_pct",
                        "mean",
                    ),
                )
                .reset_index()
                .sort_values(
                    ["上榜次数", "最近上榜日期"],
                    ascending=[False, False],
                )
                .head(10)
            )

            active["最近上榜日期"] = (
                active["最近上榜日期"]
                .dt.strftime("%Y-%m-%d")
            )

            st.dataframe(
                active.rename(
                    columns={
                        "code": "代码",
                        "name": "名称",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )


# ============================================================
# 12. 牛股雷达页面
# ============================================================

def page_stock_radar(
    quotes,
    candidates,
    predictions=None,
):

    st.markdown(
        '<div class="section-tag">STOCK RADAR</div>',
        unsafe_allow_html=True,
    )

    st.subheader("历史强势股追踪")

    if candidates.empty:

        st.info("目前没有历史候选名单。")

        return

    pred_by_code = {}
    if predictions is not None and not predictions.empty:
        _p = predictions.copy()
        _p["code"] = _p["code"].astype(str).str.zfill(6)
        _p = _p.sort_values("trade_date").drop_duplicates("code", keep="last")
        pred_by_code = dict(zip(_p["code"], _p["prob"]))

    period = st.radio(
        "统计范围",
        [5, 10, 20, 30],
        horizontal=True,
        format_func=lambda value:
            f"最近 {value} 个上榜交易日",
    )

    dates = sorted(
        candidates["trade_date"]
        .dropna()
        .unique(),
        reverse=True,
    )[:period]

    recent = candidates[
        candidates["trade_date"].isin(dates)
    ].copy()

    if recent.empty:

        st.info("所选时间范围没有记录。")

        return

    ranking = (
        recent
        .groupby(["code", "name"])
        .agg(
            上榜次数=(
                "trade_date",
                "nunique",
            ),
            平均上榜涨幅=(
                "uploaded_pct",
                "mean",
            ),
            最大上榜涨幅=(
                "uploaded_pct",
                "max",
            ),
            最近上榜日期=(
                "trade_date",
                "max",
            ),
        )
        .reset_index()
    )

    rows = []

    for _, item in ranking.iterrows():

        history = quotes[
            quotes["code"] == item["code"]
        ]

        if history.empty:

            score = 0
            latest_close = float("nan")
            ret5 = float("nan")
            volume_ratio = float("nan")

        else:

            history = calculate_indicators(
                history
            )

            latest = history.iloc[-1]

            score = calculate_technical_score(
                history
            )

            latest_close = latest["close"]

            ret5 = latest.get(
                "RET5",
                float("nan"),
            )

            volume_ratio = latest.get(
                "VOL_RATIO_5",
                float("nan"),
            )

        _code_key = str(item["code"]).zfill(6)
        _prob = pred_by_code.get(_code_key)
        _prob_pct = (
            round(float(_prob) * 100, 2)
            if _prob is not None and pd.notna(_prob)
            else "-"
        )

        rows.append(
            {
                "code": item["code"],
                "name": item["name"],
                "上榜次数": item["上榜次数"],
                "平均上榜涨幅": round(
                    item["平均上榜涨幅"],
                    2,
                ),
                "最大上榜涨幅": round(
                    item["最大上榜涨幅"],
                    2,
                ),
                "最近上榜日期": item["最近上榜日期"],
                "技术观察分": score,
                "续强概率%": _prob_pct,
                "最新收盘价": latest_close,
                "5日涨幅": ret5,
                "5日量比": volume_ratio,
            }
        )

    result = pd.DataFrame(rows)

    result = result.sort_values(
        [
            "技术观察分",
            "上榜次数",
        ],
        ascending=False,
    )

    st.caption(
        "技术观察分是透明规则指标；"
        "续强概率为逻辑回归模型基于历史上榜行为估算，"
        "样本有限，仅供参考，不构成投资建议。"
        "无预测记录显示为 —。"
    )

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    st.subheader("选择股票查看走势图")

    options = {
        f"{row['name']}（{row['code']}）":
        row["code"]
        for _, row in result.iterrows()
    }

    selected_label = st.selectbox(
        "股票",
        list(options.keys()),
        key="radar_stock_select",
    )

    selected_code = options[selected_label]

    stock = get_stock_history(
        quotes,
        selected_code,
    )

    if stock.empty:

        st.warning("这只股票暂时没有行情记录。")

        return

    latest = stock.iloc[-1]

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "最新收盘价",
        format_number(latest["close"]),
    )

    m2.metric(
        "当日涨跌幅",
        format_pct(latest["pct_chg"]),
    )

    m3.metric(
        "5日量比",
        format_number(latest["VOL_RATIO_5"]),
    )

    m4.metric(
        "20日高点回撤",
        format_pct(latest["DD20"]),
    )

    render_stock_chart_with_playback(
        stock,
        f"{selected_label} · 日K与成交量",
        key_prefix=f"radar_{selected_code}",
    )

# ============================================================
# V6.0 牛股生命周期分析
# ============================================================

def analyze_stock_lifecycle(stock, candidate_history):
    """
    根据历史上榜、价格趋势、成交量和回撤判断生命周期。

    注意：这是规则分类，不是机器学习预测。
    """

    if stock is None or stock.empty:
        return {
            "stage": "数据不足",
            "reason": "没有可用日线行情",
            "score": 0,
        }

    stock = calculate_indicators(stock)
    latest = stock.iloc[-1]

    close = latest.get("close")
    ma5 = latest.get("MA5")
    ma10 = latest.get("MA10")
    ma20 = latest.get("MA20")
    ret5 = latest.get("RET5")
    ret10 = latest.get("RET10")
    drawdown = latest.get("DD20")
    volume_ratio = latest.get("VOL_RATIO_5")

    reasons = []

    if candidate_history is None or candidate_history.empty:
        candidate_count = 0
        first_date = None
        last_date = None
    else:
        history = candidate_history.sort_values(
            "trade_date"
        )
        candidate_count = history["trade_date"].nunique()
        first_date = history["trade_date"].min()
        last_date = history["trade_date"].max()

    latest_date = latest["trade_date"]

    # 距离最近一次上榜经过多少个行情交易日
    if last_date is not None:
        elapsed = int(
            (stock["trade_date"] > last_date).sum()
        )
    else:
        elapsed = None

    # 最近20个交易日是否曾经上榜
    recent_candidates = 0

    if candidate_history is not None and not candidate_history.empty:
        last_20_dates = set(
            stock["trade_date"].tail(20)
        )
        recent_candidates = candidate_history[
            candidate_history["trade_date"].isin(last_20_dates)
        ]["trade_date"].nunique()

    above_ma5 = (
        pd.notna(ma5) and close > ma5
    )
    above_ma10 = (
        pd.notna(ma10) and close > ma10
    )
    above_ma20 = (
        pd.notna(ma20) and close > ma20
    )

    strong_volume = (
        pd.notna(volume_ratio) and volume_ratio >= 1.2
    )

    positive_ret5 = (
        pd.notna(ret5) and ret5 > 0
    )

    negative_ret10 = (
        pd.notna(ret10) and ret10 < 0
    )

    # --------------------------------------------------------
    # 规则一：二次启动
    # 曾经上榜，近期出现回调，现在重新走强
    # --------------------------------------------------------

    if (
        candidate_count >= 2
        and recent_candidates >= 1
        and above_ma5
        and above_ma10
        and strong_volume
        and positive_ret5
    ):
        stage = "二次启动"
        reasons.append("近期重新站上MA5和MA10")
        reasons.append("成交量达到5日均量的1.2倍以上")
        reasons.append("最近5个交易日涨幅为正")

    # --------------------------------------------------------
    # 规则二：加速阶段
    # 短期强势、均线多头、量能增强
    # --------------------------------------------------------

    elif (
        above_ma5
        and above_ma10
        and above_ma20
        and strong_volume
        and pd.notna(ret5)
        and ret5 >= 8
    ):
        stage = "加速阶段"
        reasons.append("收盘价站在MA5、MA10、MA20上方")
        reasons.append("最近5日涨幅达到8%以上")
        reasons.append("成交量明显放大")

    # --------------------------------------------------------
    # 规则三：启动阶段
    # 近期首次上榜，量价开始走强
    # --------------------------------------------------------

    elif (
        candidate_count >= 1
        and elapsed is not None
        and elapsed <= 3
        and above_ma5
        and strong_volume
    ):
        stage = "启动阶段"
        reasons.append("最近3个行情交易日内出现上榜记录")
        reasons.append("收盘价站上MA5")
        reasons.append("成交量明显放大")

    # --------------------------------------------------------
    # 规则四：回调阶段
    # 从近期高点回落，短期趋势转弱
    # --------------------------------------------------------

    elif (
        candidate_count >= 1
        and pd.notna(drawdown)
        and -15 <= drawdown <= -3
        and (
            not above_ma5
            or (pd.notna(ret5) and ret5 < 0)
        )
    ):
        stage = "回调阶段"
        reasons.append("距离近期高点回撤3%至15%")
        reasons.append("短期价格或5日涨幅转弱")

        if not strong_volume:
            reasons.append("成交量没有明显放大")

    # --------------------------------------------------------
    # 规则五：一轮游
    # 上榜后持续走弱，跌破中期均线
    # --------------------------------------------------------

    elif (
        candidate_count >= 1
        and pd.notna(ma20)
        and close < ma20
        and negative_ret10
        and pd.notna(drawdown)
        and drawdown <= -8
    ):
        stage = "一轮游风险"
        reasons.append("收盘价跌破MA20")
        reasons.append("最近10日涨幅为负")
        reasons.append("距离近期高点回撤达到8%以上")

    else:
        stage = "观察阶段"
        reasons.append("当前数据尚未满足明确阶段条件")

    # --------------------------------------------------------
    # 透明技术观察分
    # --------------------------------------------------------

    score = 0

    for condition in [
        above_ma5,
        above_ma10,
        above_ma20,
        strong_volume,
        positive_ret5,
    ]:
        if condition:
            score += 20

    return {
        "stage": stage,
        "reason": "；".join(reasons),
        "score": score,
        "candidate_count": candidate_count,
        "elapsed": elapsed,
        "latest_date": latest_date,
        "close": close,
        "ret5": ret5,
        "ret10": ret10,
        "drawdown": drawdown,
        "volume_ratio": volume_ratio,
    }


# ============================================================
# V6.0 生命周期分析页面
# ============================================================

def page_lifecycle(quotes, candidates):

    st.markdown(
        '<div class="section-tag">STOCK LIFE CYCLE</div>',
        unsafe_allow_html=True,
    )

    st.subheader("牛股生命周期分析")

    st.caption(
        "分析历史上榜股票当前所处阶段，"
        "识别启动、加速、回调、二次启动和一轮游风险。"
    )

    if quotes.empty or candidates.empty:
        st.info("需要同时存在历史上榜记录和日线行情。")
        return

    # 只分析历史上榜股票，不扩大到全市场
    candidate_stocks = (
        candidates[["code", "name"]]
        .drop_duplicates()
    )

    results = []

    for _, item in candidate_stocks.iterrows():

        code = item["code"]
        name = item["name"]

        stock = quotes[
            quotes["code"] == code
        ].sort_values("trade_date")

        if stock.empty:
            continue

        history = candidates[
            candidates["code"] == code
        ].copy()

        analysis = analyze_stock_lifecycle(
            stock,
            history,
        )

        results.append({
            "code": code,
            "name": name,
            "生命周期阶段": analysis["stage"],
            "技术观察分": analysis["score"],
            "历史上榜次数": analysis.get("candidate_count", 0),
            "距最近上榜交易日": analysis.get("elapsed"),
            "最新收盘价": analysis.get("close"),
            "5日涨幅": analysis.get("ret5"),
            "10日涨幅": analysis.get("ret10"),
            "20日回撤": analysis.get("drawdown"),
            "5日量比": analysis.get("volume_ratio"),
            "判断依据": analysis["reason"],
        })

    if not results:
        st.warning("目前没有可分析的股票行情。")
        return

    result = pd.DataFrame(results)

    # 阶段数量
    stage_order = [
        "启动阶段",
        "加速阶段",
        "回调阶段",
        "二次启动",
        "一轮游风险",
        "观察阶段",
        "数据不足",
    ]

    counts = (
        result["生命周期阶段"]
        .value_counts()
        .to_dict()
    )

    cols = st.columns(4)

    for i, stage in enumerate(stage_order[:4]):
        cols[i].metric(
            stage,
            counts.get(stage, 0)
        )

    c5, c6, c7 = st.columns(3)

    c5.metric("一轮游风险", counts.get("一轮游风险", 0))
    c6.metric("观察阶段", counts.get("观察阶段", 0))
    c7.metric("分析股票数", len(result))

    st.divider()

    # 阶段筛选
    selected_stage = st.selectbox(
        "筛选生命周期阶段",
        ["全部阶段"] + stage_order,
    )

    display = result.copy()

    if selected_stage != "全部阶段":
        display = display[
            display["生命周期阶段"] == selected_stage
        ]

    display = display.sort_values(
        ["技术观察分", "历史上榜次数"],
        ascending=[False, False],
    )

    st.subheader("生命周期股票名单")

    st.caption(
        "技术观察分为规则统计分，并非未来上涨概率。"
    )

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    st.subheader("查看单只股票的生命周期判断")

    options = {
        f"{row['name']}（{row['code']}）":
        row["code"]
        for _, row in display.iterrows()
    }

    if not options:
        st.info("当前筛选条件下没有股票。")
        return

    selected = st.selectbox(
        "选择股票",
        list(options.keys()),
        key="lifecycle_stock",
    )

    code = options[selected]

    stock = quotes[
        quotes["code"] == code
    ].sort_values("trade_date")

    history = candidates[
        candidates["code"] == code
    ]

    analysis = analyze_stock_lifecycle(
        stock,
        history,
    )

    st.markdown(
        f"### 当前阶段：{analysis['stage']}"
    )

    st.write("**判断依据：**")
    st.write(analysis["reason"])

    a, b, c, d = st.columns(4)

    a.metric(
        "技术观察分",
        f"{analysis['score']}/100"
    )

    b.metric(
        "历史上榜次数",
        analysis.get("candidate_count", 0)
    )

    c.metric(
        "5日涨幅",
        format_pct(analysis.get("ret5"))
    )

    d.metric(
        "20日回撤",
        format_pct(analysis.get("drawdown"))
    )

    stock_indicators = calculate_indicators(stock)

    render_stock_chart_with_playback(
        stock_indicators,
        f"{selected} · 生命周期观察",
        key_prefix=f"lifecycle_{selected}",
    )

    st.info(
        "阶段分类仅依据现有历史行情和上榜记录。"
        "由于没有完整的全市场每日涨跌分布，"
        "不能据此判断市场整体资金流向或板块轮动。"
    )

# ============================================================
# 13. 个股深度分析页面
# ============================================================

def page_stock_detail(
    quotes,
    candidates,
    candidate_details,
):

    st.markdown(
        '<div class="section-tag">EQUITY RESEARCH</div>',
        unsafe_allow_html=True,
    )

    st.subheader("个股深度分析")

    if quotes.empty:

        st.info("云端暂无行情数据。")

        return

    stock_names = (
        quotes[
            ["code", "name"]
        ]
        .drop_duplicates()
        .sort_values("code")
    )

    options = {
        f"{row['name']}（{row['code']}）":
        row["code"]
        for _, row in stock_names.iterrows()
    }

    selected_label = st.selectbox(
        "搜索或选择股票",
        list(options.keys()),
        key="detail_stock_select",
    )

    code = options[selected_label]

    stock = get_stock_history(
        quotes,
        code,
    )

    if stock.empty:

        st.warning("该股票没有可用行情。")

        return

    latest = stock.iloc[-1]

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "最新收盘",
        format_number(latest["close"]),
    )

    c2.metric(
        "当日涨跌",
        format_pct(latest["pct_chg"]),
    )

    c3.metric(
        "5日涨幅",
        format_pct(latest["RET5"]),
    )

    c4.metric(
        "5日量比",
        format_number(latest["VOL_RATIO_5"]),
    )

    c5.metric(
        "20日回撤",
        format_pct(latest["DD20"]),
    )

    st.caption(
        "行情日期："
        + latest["trade_date"].strftime("%Y-%m-%d")
        + " · 技术观察分："
        + str(calculate_technical_score(stock))
        + "/100（非预测概率）"
    )

    # K线
    render_stock_chart_with_playback(
        stock,
        f"{selected_label} · K线 / 均线 / 成交量",
        key_prefix=f"deep_{selected_label}",
    )

    # 趋势指标
    st.subheader("趋势指标")

    ma_columns = [
        "MA5",
        "MA10",
        "MA20",
        "MA60",
    ]

    ma_values = []

    for ma in ma_columns:

        value = latest.get(ma)

        ma_values.append(
            {
                "指标": ma,
                "数值": value,
                "收盘价是否在均线上方": (
                    "是"
                    if pd.notna(value)
                    and latest["close"] > value
                    else "否"
                ),
            }
        )

    st.dataframe(
        pd.DataFrame(ma_values),
        use_container_width=True,
        hide_index=True,
    )

    # 最近行情明细
    with st.expander("查看最近120个交易日行情"):

        display = stock.sort_values(
            "trade_date",
            ascending=False,
        ).head(120).copy()

        display["trade_date"] = (
            display["trade_date"]
            .dt.strftime("%Y-%m-%d")
        )

        columns = [
            "trade_date",
            "open",
            "high",
            "low",
            "close",
            "pct_chg",
            "volume",
            "amount",
            "MA5",
            "MA10",
            "MA20",
            "MA60",
        ]

        st.dataframe(
            display[columns],
            use_container_width=True,
            hide_index=True,
        )

    # 历史上榜
    st.subheader("历史上榜记录")

    stock_candidates = candidate_details[
        candidate_details["code"] == code
    ].copy()

    if stock_candidates.empty:

        st.info("该股票暂无历史上榜记录。")

    else:

        stock_candidates = (
            stock_candidates
            .sort_values(
                "trade_date",
                ascending=False,
            )
        )

        stock_candidates["trade_date"] = (
            stock_candidates["trade_date"]
            .dt.strftime("%Y-%m-%d")
        )

        st.dataframe(
            stock_candidates[
                [
                    "trade_date",
                    "uploaded_pct",
                    "listing_close",
                ]
            ].rename(
                columns={
                    "trade_date": "上榜日期",
                    "uploaded_pct": "上榜涨幅%",
                    "listing_close": "上榜收盘价",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# 14. 固定观察股页面
# ============================================================

def page_watchlist(quotes, candidate_details):

    st.markdown(
        '<div class="section-tag">WATCHLIST</div>',
        unsafe_allow_html=True,
    )

    st.subheader("固定观察股")

    st.caption(
        "京东方A和亨通光电使用云端行情记录。"
        "如果云端没有新行情，不会在本页面伪造实时价格。"
    )

    for code, name in WATCHLIST.items():

        stock = get_stock_history(
            quotes,
            code,
        )

        with st.container(border=True):

            st.markdown(
                f"### {name} "
                f"<span style='color:#8294aa;font-size:14px'>"
                f"{code}</span>",
                unsafe_allow_html=True,
            )

            if stock.empty:

                st.warning(
                    "云端暂时没有这只股票的行情记录。"
                )

                continue

            latest = stock.iloc[-1]

            a, b, c, d = st.columns(4)

            a.metric(
                "最新收盘",
                format_number(latest["close"]),
            )

            b.metric(
                "当日涨跌",
                format_pct(latest["pct_chg"]),
            )

            c.metric(
                "5日量比",
                format_number(latest["VOL_RATIO_5"]),
            )

            d.metric(
                "行情日期",
                latest["trade_date"].strftime("%Y-%m-%d"),
            )

            render_stock_chart_with_playback(
                stock,
                f"{name}（{code}）",
                key_prefix=f"watch_{code}",
            )

            history = candidate_details[
                candidate_details["code"] == code
            ]

            count = (
                history["trade_date"].nunique()
                if not history.empty
                else 0
            )

            st.caption(
                f"历史上榜次数：{count}"
            )


# ============================================================
# 15. 历史上榜记录页面
# ============================================================

def page_candidate_history(
    candidates,
    candidate_details,
):

    st.markdown(
        '<div class="section-tag">CANDIDATE HISTORY</div>',
        unsafe_allow_html=True,
    )

    st.subheader("历史上榜记录")

    if candidates.empty:

        st.info("目前没有历史上榜记录。")

        return

    dates = sorted(
        candidates["trade_date"]
        .dropna()
        .unique(),
        reverse=True,
    )

    date_options = ["全部日期"] + [
        pd.Timestamp(value).strftime("%Y-%m-%d")
        for value in dates
    ]

    selected_date = st.selectbox(
        "筛选交易日期",
        date_options,
    )

    result = candidate_details.copy()

    if selected_date != "全部日期":

        result = result[
            result["trade_date"]
            == pd.to_datetime(selected_date)
        ]

    result = result.sort_values(
        [
            "trade_date",
            "uploaded_pct",
        ],
        ascending=[
            False,
            False,
        ],
    ).copy()

    result["trade_date"] = (
        result["trade_date"]
        .dt.strftime("%Y-%m-%d")
    )

    display = result[
        [
            "trade_date",
            "code",
            "name",
            "uploaded_pct",
            "listing_close",
        ]
    ].rename(
        columns={
            "trade_date": "上榜日期",
            "code": "股票代码",
            "name": "股票名称",
            "uploaded_pct": "上榜涨幅%",
            "listing_close": "当日收盘价",
        }
    )

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
    )
# ============================================================
# 16. 主程序入口
# ============================================================

def main():

    # --------------------------------------------------------
    # 左侧导航栏
    # --------------------------------------------------------

    st.sidebar.markdown(
        """
        <div style="
            font-size:24px;
            font-weight:800;
            color:#f3f6fb;
        ">
            📈 牛股雷达
        </div>
        <div style="
            font-size:11px;
            color:#68b4ff;
            letter-spacing:2px;
        ">
            QUANT TERMINAL
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.divider()

    if st.sidebar.button(
        "↻ 刷新云端数据",
        use_container_width=True,
    ):

        clear_public_cache()
        load_public_data.clear()

        st.rerun()

    st.sidebar.caption(
        "数据缓存24小时，可手动刷新。"
    )

    st.sidebar.divider()

    page = st.sidebar.radio(
        "功能导航",
        [
            "市场总览",
            "牛股雷达",
            "牛股生命周期",
            "个股深度分析",
            "固定观察股",
            "历史上榜记录",
        ],
    )

    st.sidebar.divider()

    st.sidebar.markdown(
        "**数据范围**"
    )

    st.sidebar.caption(
        "沪深主板"
    )

    st.sidebar.caption(
        "排除 ST、创业板、科创板、北交所"
    )

    st.sidebar.caption(
        "公开只读，不提供云端写入功能"
    )

    # --------------------------------------------------------
    # 加载云端数据
    # --------------------------------------------------------

    try:

        quotes, candidates, candidate_details, predictions = (
            load_public_data()
        )

    except Exception as exc:

        st.error(
            "云端数据读取失败。"
        )

        st.exception(exc)

        st.info(
            """
            请检查 Streamlit 部署环境中的 Secrets：

            - SUPABASE_URL
            - SUPABASE_ANON_KEY

            公开网站必须使用 anon / publishable key，
            不允许使用 service_role 密钥。
            """
        )

        st.stop()

    # --------------------------------------------------------
    # 页面标题
    # --------------------------------------------------------

    render_hero()

    # --------------------------------------------------------
    # 页面路由
    # --------------------------------------------------------

    if page == "市场总览":

        page_market_overview(
            quotes,
            candidates,
            candidate_details,
            predictions,
        )

    elif page == "牛股雷达":

        page_stock_radar(
            quotes,
            candidates,
            predictions,
        )
        
    elif page == "牛股生命周期":

        page_lifecycle(
            quotes,
            candidates,
        )

    elif page == "个股深度分析":

        page_stock_detail(
            quotes,
            candidates,
            candidate_details,
        )

    elif page == "固定观察股":

        page_watchlist(
            quotes,
            candidate_details,
        )

    elif page == "历史上榜记录":

        page_candidate_history(
            candidates,
            candidate_details,
        )

    # --------------------------------------------------------
    # 页脚
    # --------------------------------------------------------

    st.sidebar.divider()

    st.sidebar.caption(
        "PUBLIC READ ONLY"
    )

    st.sidebar.caption(
        "SUPABASE ANON KEY"
    )

    st.caption(
        "牛股雷达 V6.0 · "
        "数据仅供研究参考，不构成投资建议。"
    )


# ============================================================
# 17. 启动
# ============================================================

if __name__ == "__main__":
    main()