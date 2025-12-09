"""
Simple CLI interface to chat with the trading agent.

Usage:
    python -m interfaces.cli
"""

import sys

from core.agent import TradingAgent
from src.utils import logger


def main():
    agent = TradingAgent()
    print("=== Chat Trading Agent (Paper / OpenRouter + Alpaca) ===")
    print("Type 'quit' to exit.")

    while True:
        try:
            user_msg = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break

        if user_msg.lower() in {"quit", "exit"}:
            print("Bye.")
            break

        result = agent.handle_message(user_msg, auto_execute=False)

        print("\n--- Explanation ---")
        print(result.explanation)

        print("\n--- Suggested ACTION ---")
        print(result.action.model_dump())

        print("\n--- Risk Check ---")
        status = "ALLOWED" if result.risk.allowed else "BLOCKED"
        print(status)
        if result.risk.reasons:
            for r in result.risk.reasons:
                print(f"- {r}")

        # Optionally execute
        if result.risk.allowed and result.action.intent != "no_action":
            confirm = input("Execute on Alpaca paper? [y/N]: ").strip().lower()
            if confirm == "y":
                exec_result = agent.handle_message(user_msg, auto_execute=True)
                print("\nExecuted:", exec_result.executed)
                print("Order result:", exec_result.order_result)

        print("\n")


if __name__ == "__main__":
    main()

