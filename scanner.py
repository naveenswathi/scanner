import yfinance as yf
import pandas as pd

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calculate_atr(df, period=14):
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close = (df["Low"] - df["Close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

def scan_stocks(symbols, timeframe="1d"):
    results = []
    period = "6mo" if timeframe == "1d" else "1mo"

    for symbol in symbols:
        try:
            df = yf.download(symbol, period=period, interval=timeframe, progress=False)
            if df.empty or len(df) < 30:
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df["RSI"] = calculate_rsi(df["Close"], period=14)
            df["ATR"] = calculate_atr(df, period=14)
            df["20_High"] = df["High"].rolling(20).max()
            df["Vol_Avg"] = df["Volume"].rolling(20).mean()

            latest = df.iloc[-1]
            prev = df.iloc[-2]

            price = float(latest["Close"])
            rsi = float(latest["RSI"])
            atr = float(latest["ATR"])
            high_20 = float(prev["20_High"])
            vol_ratio = float(latest["Volume"] / latest["Vol_Avg"])

            setup = None
            when_to_trade = ""
            entry_price = 0.0
            stop_loss = 0.0

            # Rule 1: About to Break Out (within 2% of 20-period high + momentum)
            if (high_20 * 0.98) <= price <= (high_20 * 1.01) and 55 <= rsi <= 72:
                setup = "Near Breakout"
                when_to_trade = "Buy on candle close above Entry (avoid first 15m)"
                entry_price = round(high_20 + (0.1 * atr), 2)
                stop_loss = round(entry_price - (1.5 * atr), 2)

            # Rule 2: RSI Oversold Reversal Watch
            elif rsi < 32:
                setup = "RSI Oversold"
                when_to_trade = "Wait for green candle close above prior high"
                entry_price = round(float(latest["High"]) + (0.05 * atr), 2)
                stop_loss = round(float(latest["Low"]) - (1.0 * atr), 2)

            if setup:
                results.append({
                    "Stock": symbol.replace(".NS", ""),
                    "Current Price (₹)": round(price, 2),
                    "RSI (14)": round(rsi, 1),
                    "Volume vs Avg": f"{round(vol_ratio, 2)}x",
                    "Setup": setup,
                    "When to Trade": when_to_trade,
                    "Entry Price (₹)": entry_price,
                    "Stop Loss (₹)": stop_loss
                })
        except Exception:
            continue

    return pd.DataFrame(results)
