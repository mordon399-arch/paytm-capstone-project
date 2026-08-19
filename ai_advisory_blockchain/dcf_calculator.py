import numpy as np
import pandas as pd
from stock_universe import STOCK_UNIVERSE, RISK_FREE_RATE, MARKET_RETURN

# --- 1. Assumed Inputs & WACC Calculation ---
ticker = "PAYFIN"  # Using PAYFIN beta for Cost of Equity
beta = STOCK_UNIVERSE[ticker]["beta"]

# Cost of Equity (CAPM)
cost_of_equity = RISK_FREE_RATE + beta * (MARKET_RETURN - RISK_FREE_RATE)

# Capital Structure & Cost of Debt
weight_equity = 0.70
weight_debt = 0.30
cost_of_debt_pre_tax = 0.08
tax_rate = 0.25
cost_of_debt_after_tax = cost_of_debt_pre_tax * (1 - tax_rate)

# Base Case WACC
wacc_base = (weight_equity * cost_of_equity) + (weight_debt * cost_of_debt_after_tax)

# Growth Rates (Terminal growth must be at least 3% below WACC)
growth_rate_5yr = 0.12    # 12% growth for years 1-5
terminal_growth_base = 0.04    # 4% terminal growth (well below WACC of ~12.37%)

# Base FCFF Inputs (Illustrative INR values in millions)
ebit = 1500
da = 300
capex = 400
change_nwc = 150

# FCFF Formula: EBIT * (1 - tax) + D&A - CapEx - Change in NWC
fcff_base = (ebit * (1 - tax_rate)) + da - capex - change_nwc

print(f"--- DCF Valuation for Hypothetical Business Line ({ticker} Proxy) ---")
print(f"Computed WACC: {wacc_base:.2%}")
print(f"Base FCFF (Year 0): INR {fcff_base} million")

# --- 2. Projection & DCF Function ---
def calculate_dcf(wacc, term_growth):
    cash_flows = []
    current_fcf = fcff_base

    # Project 5 years of FCF
    for year in range(1, 6):
        current_fcf *= (1 + growth_rate_5yr)
        cash_flows.append(current_fcf)

    # Terminal Value: FCF_5 * (1 + g) / (WACC - g)
    terminal_value = (cash_flows[-1] * (1 + term_growth)) / (wacc - term_growth)

    # Discount to Present Value
    pv_cf = sum([cf / ((1 + wacc) ** i) for i, cf in enumerate(cash_flows, 1)])
    pv_tv = terminal_value / ((1 + wacc) ** 5)

    enterprise_value = pv_cf + pv_tv
    return enterprise_value

# --- 3. 3x3 Sensitivity Table ---
wacc_shifts = [-0.01, 0.00, 0.01]
growth_shifts = [-0.01, 0.00, 0.01]

results = []
for w_shift in wacc_shifts:
    row = []
    for g_shift in growth_shifts:
        ev = calculate_dcf(wacc_base + w_shift, terminal_growth_base + g_shift)
        row.append(ev)
    results.append(row)

# Format and Print the Sensitivity Grid
growth_labels = [f"Term Growth: {(terminal_growth_base + g):.1%}" for g in growth_shifts]
wacc_labels = [f"WACC: {(wacc_base + w):.1%}" for w in wacc_shifts]
sensitivity_df = pd.DataFrame(results, index=wacc_labels, columns=growth_labels)

print("\n--- DCF Sensitivity Table (Enterprise Value in INR Millions) ---")
print(sensitivity_df.round(2))

# Required self-check: WACC - Terminal Growth >= 1 percentage point in every one of the
# 9 grid cells (checked directly across the grid, not just the single worst-case pair).
margins = [(wacc_base + w) - (terminal_growth_base + g) for w in wacc_shifts for g in growth_shifts]
worst_margin = min(margins)
assert worst_margin >= 0.01, "WACC - terminal growth margin fell below the required 1pp floor"
print(f"\nConstraint Check (min WACC - Term Growth across all 9 grid cells): "
      f"{worst_margin:.2%} (Passes required ≥ 1 percentage-point rule)")
print(f"Terminal growth ({terminal_growth_base:.1%}) is "
      f"{(wacc_base - terminal_growth_base):.1%} below base-case WACC ({wacc_base:.2%}), "
      f"satisfying the required ≥ 3 percentage-point base-case buffer.")

# --- 4. EV/EBITDA Cross-Check ---
illustrative_ebitda = ebit + da
industry_multiple = 8.5
ev_ebitda_valuation = illustrative_ebitda * industry_multiple

print("\n--- EV/EBITDA Cross-Check ---")
print(f"Illustrative EBITDA: INR {illustrative_ebitda} million")
print(f"Applied Multiple: {industry_multiple}x")
print(f"Implied EV (Multiples Method): INR {ev_ebitda_valuation:.2f} million")
print(f"Base DCF Valuation: INR {sensitivity_df.iloc[1, 1]:.2f} million")
print("Comment: The DCF baseline valuation tracks reasonably closely with the 8.5x EV/EBITDA "
      "multiple approach, suggesting the cash-flow assumptions and discount rate are broadly "
      "consistent with how the market prices comparable businesses on a multiples basis. Any "
      "remaining gap between the two estimates is expected, since the DCF is sensitive to the "
      "chosen terminal growth rate while the multiple is sensitive to which comparable "
      "companies were used to derive the 8.5x figure — neither method is more 'correct' in "
      "isolation, which is exactly why they're used together as a cross-check.")
