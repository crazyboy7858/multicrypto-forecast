# Multi‑Crypto Forecast (Streamlit Cloud Ready)

**What it does**
- Pulls daily OHLC from Yahoo Finance for multiple cryptos (BTC‑USD, ETH‑USD, SOL‑USD…).
- Fits **Prophet** models per asset and produces **yhat / upper / lower**.
- Shows candlestick history + forecast line and band.
- Gives a plain‑English **movement summary** (increase/decrease) for the chosen horizon.

## Quick Deploy (Streamlit Cloud, free)

1. Create a **public GitHub repo** (e.g., `multicrypto-forecast`).
2. Upload `app.py`, `requirements.txt`, `README.md`.
3. On **Streamlit Cloud** → New app → Select your repo → Main file: `app.py` → Deploy.

## Local Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tips
- Use tickers like `BTC-USD`, `ETH-USD`, `SOL-USD`, `BNB-USD`.
- Adjust **History (years)** and **Horizon (days)** in the sidebar.
- Toggle **Forecast table** and **Prophet components** for extra detail.

> Educational purposes only. Not investment advice.