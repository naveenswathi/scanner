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

def scan_stocks(symbols, timeframe="1d", breakout_pct=2.5, rsi_oversold=32, rr_ratio=2.0):
    setups = []
    all_stocks = []
    period = "1y" if timeframe == "1d" else "1mo"

    for symbol in symbols:
        try:
            df = yf.download(symbol, period=period, interval=timeframe, progress=False)
            if df.empty or len(df) < 30:
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df["RSI"] = calculate_rsi(df["Close"], period=14)
            df["ATR"] = calculate_atr(df, period=14)
            df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
            df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
            df["20_High"] = df["High"].rolling(20).max()
            df["Vol_Avg"] = df["Volume"].rolling(20).mean()

            latest = df.iloc[-1]
            prev = df.iloc[-2]

            price = float(latest["Close"])
            rsi = float(latest["RSI"])
            atr = float(latest["ATR"])
            ema20 = float(latest["EMA_20"])
            ema50 = float(latest["EMA_50"])
            high_20 = float(prev["20_High"])
            vol_ratio = float(latest["Volume"] / latest["Vol_Avg"]) if latest["Vol_Avg"] > 0 else 0.0

            # Distance to 20-period breakout high (%)
            dist_to_breakout = round(((high_20 - price) / price) * 100, 2)
            trend = "Bullish (>50 EMA)" if price > ema50 else "Weak (<50 EMA)"

            signal = "Watch / Neutral"
            when_to_trade = "Wait for setup"
            entry_price = round(high_20 + (0.1 * atr), 2)
            stop_loss = round(entry_price - (1.5 * atr), 2)

            # Setup 1: About to Break Out (within breakout_pct% of 20-period high + bullish RSI)
            if (-1.0 <= dist_to_breakout <= breakout_pct) and (52 <= rsi <= 74):
                signal = "🚀 Near Breakout"
                when_to_trade = "Buy on candle close > Entry (skip first 15m)"
                entry_price = round(high_20 + (0.1 * atr), 2)
                stop_loss = round(entry_price - (1.5 * atr), 2)

            # Setup 2: Strong Uptrend Pullback to 20 EMA
            elif (price > ema50) and (abs(price - ema20) / ema20 <= 0.012) and (45 <= rsi <= 60):
                signal = "🔄 EMA20 Pullback"
                when_to_trade = "Buy on bounce above current candle high"
                entry_price = round(float(latest["High"]) + (0.05 * atr), 2)
                stop_loss = round(min(float(latest["Low"]), ema20) - (0.8 * atr), 2)

            # Setup 3: RSI Oversold Reversal Watch
            elif rsi <= rsi_oversold:
                signal = "💎 RSI Oversold"
                when_to_trade = "Wait for green candle close > prior high"
                entry_price = round(float(latest["High"]) + (0.05 * atr), 2)
                stop_loss = round(float(latest["Low"]) - (1.0 * atr), 2)

            risk = max(entry_price - stop_loss, 0.05)
            target_1 = round(entry_price + (1.2 * risk), 2)
            target_2 = round(entry_price + (rr_ratio * risk), 2)

            clean_name = symbol.replace(".NS", "")
            row_data = {
                "Stock": clean_name,
                "Signal": signal,
                "Price (₹)": round(price, 2),
                "RSI (14)": round(rsi, 1),
                "To Breakout (%)": dist_to_breakout,
                "Vol Spike": f"{round(vol_ratio, 2)}x",
                "Trend": trend,
                "When to Trade": when_to_trade,
                "Entry (₹)": entry_price,
                "Stop Loss (₹)": stop_loss,
                "Target 1 (₹)": target_1,
                "Target 2 (₹)": target_2
            }

            all_stocks.append(row_data)
            if signal != "Watch / Neutral":
                setups.append(row_data)

        except Exception:
            continue

    df_all = pd.DataFrame(all_stocks)
    df_setups = pd.DataFrame(setups)

    if not df_all.empty:
        df_all = df_all.sort_values(by="To Breakout (%)", ascending=True)

    return df_setups, df_all
