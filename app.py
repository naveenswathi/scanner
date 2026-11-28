import streamlit as st
from watchlist import NSE_STOCKS
from scanner import scan_stocks

st.set_page_config(page_title="NSE Stock Scanner", page_icon="📈", layout="centered")
st.title("📈 NSE RSI & Breakout Scanner")

# Mobile-friendly stock input box
default_list = ", ".join([s.replace(".NS", "") for s in NSE_STOCKS])
user_input = st.text_area(
    "Enter NSE Stock Symbols (comma or new-line separated):",
    value=default_list,
    height=120
)

timeframe = st.selectbox("Candle Timeframe", ["1d", "1h", "15m"], index=0)

if st.button("🔍 Run Scan Now", use_container_width=True):
    # Clean user input and automatically add .NS suffix if missing
    raw_symbols = [s.strip().upper() for s in user_input.replace("\n", ",").split(",") if s.strip()]
    formatted_symbols = [s if s.endswith(".NS") else f"{s}.NS" for s in raw_symbols]

    if not formatted_symbols:
        st.warning("Please enter at least one stock symbol.")
    else:
        with st.spinner(f"Scanning {len(formatted_symbols)} stocks..."):
            df_results = scan_stocks(formatted_symbols, timeframe=timeframe)

        if df_results.empty:
            st.info("No stocks matched your RSI or breakout rules right now.")
        else:
            st.success(f"Found {len(df_results)} setups!")
            st.dataframe(df_results, use_container_width=True, hide_index=True)
