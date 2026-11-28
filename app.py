import streamlit as st
from scanner import scan_stocks

st.set_page_config(page_title="NSE Pro Scanner", page_icon="📈", layout="wide")
st.title("📈 NSE RSI & Breakout Scanner")
st.caption("Rule-based technical scanner for educational research—not financial advice.")

# 1. Dynamic Stock Input (No hardcoded list)
user_input = st.text_area(
    "Enter NSE Stock Symbols (comma or new-line separated):",
    placeholder="Example: RELIANCE, TCS, HAL, BEL, TRENT, ZOMATO, SBIN",
    height=110
)

uploaded_file = st.file_uploader("Or upload a .txt / .csv file of symbols", type=["txt", "csv"])

# 2. Timeframe & Customizable Rules
col1, col2 = st.columns(2)
with col1:
    timeframe = st.selectbox("Candle Timeframe", ["1d", "1h", "15m"], index=0)
with col2:
    rr_ratio = st.selectbox("Target Risk:Reward", [1.5, 2.0, 2.5, 3.0], index=1)

with st.expander("⚙️ Customize Scanner Thresholds"):
    breakout_pct = st.slider("Max % Distance from 20-Candle High (Breakout Zone)", 0.5, 5.0, 2.5, 0.5)
    rsi_oversold = st.slider("RSI Oversold Threshold", 20, 40, 32, 1)

# 3. Run Scan
if st.button("🔍 Scan Stocks Now", type="primary", use_container_width=True):
    combined_text = user_input
    if uploaded_file is not None:
        combined_text += "," + uploaded_file.read().decode("utf-8")

    raw_symbols = [
        s.strip().upper()
        for s in combined_text.replace("\n", ",").split(",")
        if s.strip()
    ]
    unique_symbols = list(dict.fromkeys(raw_symbols))
    formatted_symbols = [s if s.endswith(".NS") else f"{s}.NS" for s in unique_symbols]

    if not formatted_symbols:
        st.warning("Please enter at least one NSE stock symbol or upload a file.")
    else:
        with st.spinner(f"Analyzing {len(formatted_symbols)} stocks..."):
            df_setups, df_all = scan_stocks(
                formatted_symbols,
                timeframe=timeframe,
                breakout_pct=breakout_pct,
                rsi_oversold=rsi_oversold,
                rr_ratio=rr_ratio
            )

        if df_all.empty:
            st.error("Could not fetch data. Check that your NSE symbols are spelled accurately (e.g., TATAMOTORS, M&M, BAJAJ-AUTO).")
        else:
            # Top summary metrics
            m1, m2, m3 = st.columns(3)
            m1.metric("Stocks Scanned", len(df_all))
            m2.metric("Actionable Setups", len(df_setups))
            closest_stock = df_all.iloc[0]["Stock"]
            closest_dist = df_all.iloc[0]["To Breakout (%)"]
            m3.metric("Closest to Breakout", f"{closest_stock} ({closest_dist}%)")

            # Two organized tabs for mobile readability
            tab1, tab2 = st.tabs([f"🔥 Trade Setups ({len(df_setups)})", f"📋 All Stocks ({len(df_all)})"])

            with tab1:
                if df_setups.empty:
                    st.info("No immediate breakout/pullback/oversold triggers right now. Check the 'All Stocks' tab to see which stocks are closest.")
                else:
                    st.dataframe(df_setups, use_container_width=True, hide_index=True)

            with tab2:
                st.dataframe(df_all, use_container_width=True, hide_index=True)

            # Export button
            csv = df_all.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Download Full Scan (CSV)",
                data=csv,
                file_name="nse_scan_results.csv",
                mime="text/csv",
                use_container_width=True
            )
