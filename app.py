import streamlit as st
from scanner import scan_stocks

st.set_page_config(page_title="NSE Stock Scanner", page_icon="📈", layout="centered")
st.title("📈 NSE RSI & Breakout Scanner")

# Option A: Type or paste symbols directly on your phone
user_input = st.text_area(
    "Type or Paste NSE Stock Symbols (comma or new-line separated):",
    placeholder="Example: RELIANCE, TCS, HAL, BEL, ZOMATO",
    height=130
)

# Option B: Upload a simple .txt or .csv list from your phone
uploaded_file = st.file_uploader("Or upload a .txt / .csv file of symbols", type=["txt", "csv"])

timeframe = st.selectbox("Candle Timeframe", ["1d", "1h", "15m"], index=0)

if st.button("🔍 Run Scan Now", use_container_width=True):
    combined_text = user_input
    if uploaded_file is not None:
        file_content = uploaded_file.read().decode("utf-8")
        combined_text += "," + file_content

    # Clean symbols and automatically append .NS
    raw_symbols = [
        s.strip().upper()
        for s in combined_text.replace("\n", ",").split(",")
        if s.strip()
    ]
    # Remove duplicates while keeping order
    unique_symbols = list(dict.fromkeys(raw_symbols))
    formatted_symbols = [s if s.endswith(".NS") else f"{s}.NS" for s in unique_symbols]

    if not formatted_symbols:
        st.warning("Please type at least one NSE stock symbol or upload a file.")
    else:
        with st.spinner(f"Scanning {len(formatted_symbols)} stocks..."):
            df_results = scan_stocks(formatted_symbols, timeframe=timeframe)

        if df_results.empty:
            st.info("No stocks matched your RSI or breakout rules right now.")
        else:
            st.success(f"Found {len(df_results)} matching setups!")
            st.dataframe(df_results, use_container_width=True, hide_index=True)
