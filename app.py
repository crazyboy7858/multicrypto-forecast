# app.py — Multi‑Crypto Forecast Dashboard (Streamlit + Prophet + yfinance)
# Features:
# - Select multiple cryptos (BTC-USD, ETH-USD, etc.)
# - Daily data via Yahoo Finance
# - Prophet forecasts with yhat / upper / lower + movement summary
# - Plotly charts + per‑asset tabs
# - Robust data handling for empty/NaN/future dates

import warnings
warnings.filterwarnings("ignore")

from datetime import date, datetime, timedelta
import pandas as pd
import numpy as np
import streamlit as st
import yfinance as yf

# Prophet
try:
    from prophet import Prophet
    PROPHET_OK = True
except Exception as e:
    PROPHET_OK = False

import plotly.graph_objects as go

st.set_page_config(page_title="Multi‑Crypto Forecast", layout="wide")
st.title("📈 Multi‑Crypto Price Forecasts")
st.caption("Daily OHLC from Yahoo Finance → Prophet forecasts with confidence bands. Educational use only.")

# ---------------- Sidebar ----------------
default_list = ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD"]
symbols = st.sidebar.text_area("Symbols (comma-separated, Yahoo format)", value=",".join(default_list))
symbols = [s.strip() for s in symbols.split(",") if s.strip()]

period_years = st.sidebar.slider("History (years)", min_value=1, max_value=10, value=3, step=1)
horizon_days = st.sidebar.slider("Forecast horizon (days)", min_value=7, max_value=120, value=30, step=1)
show_table = st.sidebar.checkbox("Show forecast table", value=False)
show_components = st.sidebar.checkbox("Show Prophet components", value=False)
st.sidebar.info("Tip: Use tickers like BTC-USD, ETH-USD, SOL-USD.")

if not PROPHET_OK:
    st.error("Prophet is not installed. Add `prophet` to requirements.txt (already included for Streamlit Cloud).")
    st.stop()

# --------------- Helpers -----------------
@st.cache_data(show_spinner=False)
def load_history(symbol: str, start_date: date):
    """Download daily OHLC from Yahoo Finance and sanitize data."""
    try:
        df = yf.download(symbol, start=start_date, end=date.today(), interval="1d", auto_adjust=True, progress=False)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.rename(columns={
            "Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close", "Volume": "volume"
        }).reset_index(names="date")
        # Keep only up to 'today' to avoid placeholder future dates
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        df = df[df["date"] <= pd.to_datetime(date.today())]
        # Drop duplicates / NaNs
        df = df.dropna(subset=["close"]).drop_duplicates(subset=["date"]).sort_values("date")
        return df
    except Exception:
        return pd.DataFrame()

def to_prophet(df: pd.DataFrame) -> pd.DataFrame:
    d = df[["date", "close"]].rename(columns={"date":"ds","close":"y"}).copy()
    d["y"] = pd.to_numeric(d["y"], errors="coerce")
    d = d.dropna()
    return d

def fit_forecast(df_prophet: pd.DataFrame, horizon_days: int):
    m = Prophet(daily_seasonality=True, weekly_seasonality=True)
    m.fit(df_prophet)
    future = m.make_future_dataframe(periods=horizon_days, freq="D", include_history=True)
    fc = m.predict(future)
    return m, fc

def make_chart(df_hist: pd.DataFrame, fc: pd.DataFrame, symbol: str):
    # Merge last year of history plus forecast
    hist_tail = df_hist.tail(365).copy()
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=hist_tail["date"], open=hist_tail["open"], high=hist_tail["high"],
        low=hist_tail["low"], close=hist_tail["close"], name="OHLC"
    ))
    # Forecast median and band
    fcut = fc[["ds","yhat","yhat_lower","yhat_upper"]].copy()
    fig.add_trace(go.Scatter(x=fcut["ds"], y=fcut["yhat"], name="Forecast (yhat)"))
    fig.add_trace(go.Scatter(x=fcut["ds"], y=fcut["yhat_upper"], name="Upper", line=dict(dash="dash")))
    fig.add_trace(go.Scatter(x=fcut["ds"], y=fcut["yhat_lower"], name="Lower", line=dict(dash="dash")))
    fig.update_layout(title=f"{symbol} — History & {len(fcut)-len(hist_tail)}‑day Forecast",
                      xaxis_title="Date", yaxis_title="Price", height=520)
    return fig

def movement_summary(df_hist: pd.DataFrame, fc: pd.DataFrame, horizon_days: int):
    """Return plain‑English movement for next N days using yhat trajectory."""
    last_hist = float(df_hist["close"].iloc[-1])
    end_yhat = float(fc["yhat"].iloc[-1])
    change = end_yhat - last_hist
    pct = (change / last_hist) * 100 if last_hist else 0.0
    direction = "increase" if change > 0 else "decrease" if change < 0 else "stay flat"
    # Confidence proxy: overlap of last price with [lower, upper] on last forecast day
    last_row = fc.iloc[-1]
    in_band = (last_hist >= float(last_row["yhat_lower"])) and (last_hist <= float(last_row["yhat_upper"]))
    conf = "medium" if in_band else "low"
    return direction, pct, last_hist, end_yhat, conf

# --------------- Run ---------------------
start_date = date.today() - timedelta(days=365*period_years)

if not symbols:
    st.warning("Please enter at least one symbol in the sidebar.")
    st.stop()

tabs = st.tabs(symbols)

for i, sym in enumerate(symbols):
    with tabs[i]:
        st.subheader(sym)
        hist = load_history(sym, start_date)
        if hist.empty or len(hist) < 50:
            st.error("No sufficient data for this symbol. Try another or reduce years.")
            continue
        dprophet = to_prophet(hist)
        if dprophet.empty or len(dprophet) < 50:
            st.error("Data not usable after cleaning. Try another symbol.")
            continue
        try:
            m, fc = fit_forecast(dprophet, horizon_days=horizon_days)
        except Exception as e:
            st.error(f"Forecast failed: {e}")
            continue

        # Chart
        fig = make_chart(hist, fc, sym)
        st.plotly_chart(fig, use_container_width=True)

        # Movement summary
        direction, pct, last_hist, end_yhat, conf = movement_summary(hist, fc, horizon_days)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Last Close", f"{last_hist:,.2f}")
        col2.metric(f"Forecast in {horizon_days}d (yhat)", f"{end_yhat:,.2f}")
        col3.metric("Projected Change", f"{pct:+.2f}%")
        col4.metric("Signal", f"{direction.upper()} ({conf} confidence)")

        if show_table:
            st.markdown("**Forecast tail**")
            st.dataframe(fc[["ds","yhat","yhat_lower","yhat_upper"]].tail(15), use_container_width=True)

        if show_components:
            # Lazy import plotting to avoid heavy deps cost if not used
            from prophet.plot import plot_components_plotly
            st.plotly_chart(plot_components_plotly(m, fc), use_container_width=True)

st.markdown("---")
st.caption("Notes: Prophet provides statistical forecasts with uncertainty bands — not trading advice. Consider combining with risk controls.")