import os
from stock_universe import STOCK_UNIVERSE

MOCK_LLM = int(os.environ.get("MOCK_LLM", 1))

def run_debate(ticker="PAYTECH"):
    # Retrieve the actual numeric values for the chosen ticker
    data = STOCK_UNIVERSE[ticker]
    beta = data["beta"]
    expected_return = data["analyst_expected_return"]
    std_dev = data["std_dev"]

    print(f"--- 3-Agent Debate for {ticker} ---")

    # MOCK MODE: Graded baseline using templates and actual values
    if MOCK_LLM == 1:
        # Bull Agent
        bull_argument = (f"Bull: With an expected return of {expected_return:.1%} against a beta of {beta:.2f}, "
                         f"{ticker} offers attractive risk-adjusted upside.")
        print(bull_argument)

        # Bear Agent
        bear_argument = (f"Bear: However, we must consider the high volatility. A standard deviation of {std_dev:.1%} "
                         f"presents a significant downside risk that should not be ignored.")
        print(bear_argument)

        # Synthesizer Agent
        synthesizer_summary = (f"Synthesizer: Both sides raise valid points. While {ticker}'s expected return of {expected_return:.1%} is compelling, "
                               f"the {std_dev:.1%} volatility requires careful position sizing. Investors should balance this upside potential "
                               f"against the inherent market risk indicated by its {beta:.2f} beta.")
        print(synthesizer_summary)

if __name__ == "__main__":
    # Execute the debate for one chosen ticker (e.g., PAYTECH)
    run_debate("PAYTECH")
