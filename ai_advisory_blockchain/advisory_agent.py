import os
import math
from stock_universe import STOCK_UNIVERSE, RISK_FREE_RATE, MARKET_RETURN
from investor_profiles import INVESTOR_PROFILES

MOCK_LLM = int(os.environ.get("MOCK_LLM", 1))

# Prescribed Allocation Rules
ALLOCATIONS = {
    "Conservative": ["PAYBOND", "PAYGOLD", "PAYRETAIL"],
    "Moderate": ["PAYRETAIL", "PAYINFRA", "PAYGOLD"],
    "Aggressive": ["PAYTECH", "PAYFIN", "PAYINFRA"]
}

# ACT: Tool function to fetch stock data
def get_stock_data(ticker):
    return STOCK_UNIVERSE[ticker]

def run_advisory_agent(investor):
    # 1. THINK: Determine allocation
    investor_id = investor["investor_id"]
    risk_tol = investor["risk_tolerance"]
    tickers = ALLOCATIONS[risk_tol]

    # 2. ACT: Call tool for data
    stock_data = {t: get_stock_data(t) for t in tickers}

    # 3. OBSERVE -> DECIDE: Compute CAPM and Variance
    expected_returns = []
    std_devs = []

    for t in tickers:
        beta = stock_data[t]["beta"]
        # E(R) = R_f + beta * (E(R_m) - R_f) -> using ONLY beta
        er = RISK_FREE_RATE + beta * (MARKET_RETURN - RISK_FREE_RATE)
        expected_returns.append(er)
        std_devs.append(stock_data[t]["std_dev"])

    # Weight-averaged portfolio return (1/3 each)
    w = 1 / 3
    weights = {t: w for t in tickers}
    port_return = sum(expected_returns) * w

    # Portfolio Variance & Standard Deviation
    rho = 0.3
    var_terms = sum((w**2) * (s**2) for s in std_devs)
    cov_terms = 0
    for i in range(len(std_devs)):
        for j in range(i + 1, len(std_devs)):
            cov = rho * std_devs[i] * std_devs[j]
            cov_terms += 2 * w * w * cov
    port_variance = var_terms + cov_terms

    port_std = math.sqrt(port_variance)

    print(f"\n--- Processing {investor_id} ({risk_tol}) ---")

    # Build the structured result that is returned regardless of outcome,
    # so callers always have every computed number available, not just text.
    result = {
        "investor_id": investor_id,
        "risk_tolerance": risk_tol,
        "tickers": tickers,
        "weights": weights,
        "expected_portfolio_return": port_return,
        "portfolio_variance": port_variance,
        "portfolio_std_dev": port_std,
        "escalation_status": None,
        "narrative": None,
    }

    # 4. HUMAN-IN-THE-LOOP ESCALATION
    if port_std > 0.20:
        result["escalation_status"] = "ESCALATED_TO_HUMAN_ADVISOR"
        print(f"ESCALATED_TO_HUMAN_ADVISOR: Computed volatility of {port_std:.2%} exceeds the 20% threshold.")
        print(f"  tickers={tickers} weights={weights}")
        print(f"  expected_portfolio_return={port_return:.2%} portfolio_variance={port_variance:.6f} "
              f"portfolio_std_dev={port_std:.2%}")
        # The narrative is still produced (per MOCK_LLM rules below) and attached,
        # even though the recommendation is not auto-finalized — a human advisor
        # reviewing the escalation benefits from seeing the computed narrative too.
        if MOCK_LLM == 1:
            result["narrative"] = (
                f"For {risk_tol} investor {investor_id}, computed volatility of {port_std:.1%} "
                f"exceeds the 20% auto-finalization threshold, so this recommendation "
                f"(allocation across {tickers}, expected portfolio return of {port_return:.1%}) "
                f"has been escalated to a human advisor rather than auto-finalized."
            )
            print(result["narrative"])
        return result

    result["escalation_status"] = "FINALIZED"

    # 5. NARRATIVE OUTPUT (Mock LLM)
    if MOCK_LLM == 1:
        narrative = (f"For {risk_tol} investor {investor_id}, we recommend an allocation across "
                     f"{tickers} with an expected portfolio return of {port_return:.1%} and volatility of {port_std:.1%}.")
        result["narrative"] = narrative
        print(narrative)

    return result

if __name__ == "__main__":
    for profile in INVESTOR_PROFILES:
        run_advisory_agent(profile)
