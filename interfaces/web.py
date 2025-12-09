"""
Web interface for the AI Trading Agent using Streamlit.

Run with:
    streamlit run interfaces/web.py
"""

import streamlit as st
import pandas as pd
import os
import sys

# Ensure we can import from root
sys.path.insert(0, os.getcwd())

from core.agent import TradingAgent
from config.settings import settings

st.set_page_config(page_title="AI Trading Agent", page_icon="📈", layout="wide")


def init_state():
    if "agent" not in st.session_state:
        try:
            st.session_state.agent = TradingAgent()
            st.session_state.messages = []  # Chat history
            st.session_state.pending_action = None  # Action waiting for confirmation
        except Exception as e:
            st.error(f"Failed to initialize agent: {e}")
            st.stop()


def main():
    init_state()

    st.title("📈 AI Trading Agent (Paper)")
    st.caption(f"Mode: {settings.trading_mode.upper()} | Capital: ${settings.capital:,.2f}")

    # Sidebar: Account Stats
    with st.sidebar:
        st.header("Account Snapshot")
        if st.button("Refresh Data"):
            st.rerun()

        try:
            # Fetch live data directly from Alpaca client
            acct = st.session_state.agent.alpaca.get_account()
            positions = st.session_state.agent.alpaca.get_positions()

            st.metric("Equity", f"${acct['equity']:,.2f}")
            st.metric("Buying Power", f"${acct['buying_power']:,.2f}")
            st.metric("Day P/L", "N/A")  # Alpaca paper sometimes lags on P/L calc

            st.subheader("Positions")
            if positions:
                df = pd.DataFrame(positions)
                st.dataframe(
                    df[["symbol", "qty", "market_value", "unrealized_pl"]],
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("No open positions")

        except Exception as e:
            st.error(f"Error fetching account: {e}")

    # Main Chat Interface
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "action" in msg and msg["action"]:
                with st.expander("Suggested Action", expanded=False):
                    st.json(msg["action"])

    # Input
    if prompt := st.chat_input("Ask for a trade (e.g., 'Buy 10 AAPL')"):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Get Agent Response
        with st.chat_message("assistant"):
            with st.spinner("Analyzing market & risk..."):
                result = st.session_state.agent.handle_message(prompt, auto_execute=False)

            st.markdown(result.explanation)

            action_data = result.action.model_dump()
            
            # Display Action & Risk Check
            if result.action.intent != "no_action":
                st.info(f"**Action:** {result.action.intent.upper()} {result.action.symbol} {result.action.side}")
                
                if result.risk.allowed:
                    st.success("✅ Risk Check Passed")
                    
                    # Store for execution button (Streamlit is stateless, so we execute immediately or use callbacks)
                    # For simplicity in this chat flow, we'll use a button right here that triggers a callback
                    col1, col2 = st.columns([1, 4])
                    with col1:
                        if st.button("Execute Trade", key=f"exec_{len(st.session_state.messages)}"):
                            with st.spinner("Executing..."):
                                exec_res = st.session_state.agent.handle_message(prompt, auto_execute=True)
                                if exec_res.executed:
                                    st.toast("Order Submitted!", icon="🚀")
                                    st.json(exec_res.order_result)
                                    # Append execution note
                                    st.session_state.messages.append({
                                        "role": "assistant", 
                                        "content": f"✅ Executed: {result.action.intent} {result.action.symbol}"
                                    })
                                else:
                                    st.error("Execution failed.")
                else:
                    st.error(f"❌ Risk Blocked: {', '.join(result.risk.reasons)}")
            
            # Save assistant response to history
            st.session_state.messages.append({
                "role": "assistant",
                "content": result.explanation,
                "action": action_data
            })


if __name__ == "__main__":
    main()

