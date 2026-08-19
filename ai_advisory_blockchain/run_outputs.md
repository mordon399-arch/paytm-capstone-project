# Recorded Run Transcripts — Part 3 (AI-Augmented Advisory & Blockchain Risk)

All output below was captured by actually executing the committed scripts with
`MOCK_LLM` left at its default (unset, which the scripts read as `MOCK_LLM=1`) —
the fully deterministic, keyless mock path. No network/LLM API calls were made to
produce any of this output. Nothing in this file is hand-typed or invented; it is
copy-pasted stdout from running each script exactly as committed.

---

## 1. Portfolio Advisory Agent — all 5 investor profiles (`advisory_agent.py`)

Run as: `MOCK_LLM=1 python3 advisory_agent.py`

```
--- Processing INV01 (Conservative) ---
For Conservative investor INV01, we recommend an allocation across ['PAYBOND', 'PAYGOLD', 'PAYRETAIL'] with an expected portfolio return of 9.2% and volatility of 8.4%.

--- Processing INV02 (Moderate) ---
For Moderate investor INV02, we recommend an allocation across ['PAYRETAIL', 'PAYINFRA', 'PAYGOLD'] with an expected portfolio return of 11.3% and volatility of 12.6%.

--- Processing INV03 (Aggressive) ---
ESCALATED_TO_HUMAN_ADVISOR: Computed volatility of 20.58% exceeds the 20% threshold.
  tickers=['PAYTECH', 'PAYFIN', 'PAYINFRA'] weights={'PAYTECH': 0.3333333333333333, 'PAYFIN': 0.3333333333333333, 'PAYINFRA': 0.3333333333333333}
  expected_portfolio_return=15.00% portfolio_variance=0.042373 portfolio_std_dev=20.58%
For Aggressive investor INV03, computed volatility of 20.6% exceeds the 20% auto-finalization threshold, so this recommendation (allocation across ['PAYTECH', 'PAYFIN', 'PAYINFRA'], expected portfolio return of 15.0%) has been escalated to a human advisor rather than auto-finalized.

--- Processing INV04 (Moderate) ---
For Moderate investor INV04, we recommend an allocation across ['PAYRETAIL', 'PAYINFRA', 'PAYGOLD'] with an expected portfolio return of 11.3% and volatility of 12.6%.

--- Processing INV05 (Aggressive) ---
ESCALATED_TO_HUMAN_ADVISOR: Computed volatility of 20.58% exceeds the 20% threshold.
  tickers=['PAYTECH', 'PAYFIN', 'PAYINFRA'] weights={'PAYTECH': 0.3333333333333333, 'PAYFIN': 0.3333333333333333, 'PAYINFRA': 0.3333333333333333}
  expected_portfolio_return=15.00% portfolio_variance=0.042373 portfolio_std_dev=20.58%
For Aggressive investor INV05, computed volatility of 20.6% exceeds the 20% auto-finalization threshold, so this recommendation (allocation across ['PAYTECH', 'PAYFIN', 'PAYINFRA'], expected portfolio return of 15.0%) has been escalated to a human advisor rather than auto-finalized.
```

**Escalation pattern check:** INV01 (Conservative, ~8.44% std dev) and INV02/INV04
(Moderate, ~12.57% std dev) do **not** escalate; INV03 and INV05 (Aggressive, ~20.58%
std dev) **do** escalate — matching the deterministic pattern required by the brief.
Each `run_advisory_agent(...)` call now returns a structured result dict containing
`investor_id`, `risk_tolerance`, `tickers`, `weights`, `expected_portfolio_return`,
`portfolio_variance`, `portfolio_std_dev`, `escalation_status`
(`"FINALIZED"` or `"ESCALATED_TO_HUMAN_ADVISOR"`), and `narrative` — not just printed
text — so all computed numbers are available programmatically even on the escalated path.

---

## 2. Structured Disclosure Extraction — all 6 snippets (`extract_disclosure.py`)

Run as: `MOCK_LLM=1 python3 extract_disclosure.py`

```
--- Disclosure Extraction Results ---

doc_01:
{
  "risk_flags": [],
  "hedging_detected": true,
  "sentiment": "cautious"
}

doc_02:
{
  "risk_flags": [
    "litigation"
  ],
  "hedging_detected": false,
  "sentiment": "neutral"
}

doc_03:
{
  "risk_flags": [
    "customer concentration"
  ],
  "hedging_detected": false,
  "sentiment": "neutral"
}

doc_04:
{
  "risk_flags": [],
  "hedging_detected": true,
  "sentiment": "cautious"
}

doc_05:
{
  "risk_flags": [],
  "hedging_detected": false,
  "sentiment": "confident"
}

doc_06:
{
  "risk_flags": [
    "regulatory"
  ],
  "hedging_detected": false,
  "sentiment": "neutral"
}
```

**Acceptance checks:** doc_02 (litigation matter) is correctly flagged with
`"litigation"` in `risk_flags`; doc_01 and doc_04 are correctly flagged
`hedging_detected: true` (via "assuming" / "cautiously" / "visibility"); doc_05
(board-approved capex plan) is correctly classified `"confident"`.

---

## 3. Multi-Agent Debate Demo — PAYTECH (`debate.py`)

Run as: `MOCK_LLM=1 python3 debate.py`

```
--- 3-Agent Debate for PAYTECH ---
Bull: With an expected return of 19.0% against a beta of 1.55, PAYTECH offers attractive risk-adjusted upside.
Bear: However, we must consider the high volatility. A standard deviation of 34.0% presents a significant downside risk that should not be ignored.
Synthesizer: Both sides raise valid points. While PAYTECH's expected return of 19.0% is compelling, the 34.0% volatility requires careful position sizing. Investors should balance this upside potential against the inherent market risk indicated by its 1.55 beta.
```

Each agent's argument references PAYTECH's actual numbers from `STOCK_UNIVERSE`
(beta 1.55, analyst_expected_return 19.0%, std_dev 34.0%).

---

## 4. DCF Valuation Calculator (`dcf_calculator.py`)

Run as: `MOCK_LLM=1 python3 dcf_calculator.py`

```
--- DCF Valuation for Hypothetical Business Line (PAYFIN Proxy) ---
Computed WACC: 12.37%
Base FCFF (Year 0): INR 875.0 million

--- DCF Sensitivity Table (Enterprise Value in INR Millions) ---
             Term Growth: 3.0%  Term Growth: 4.0%  Term Growth: 5.0%
WACC: 11.4%           15525.45           17150.37           19285.47
WACC: 12.4%           13793.12           15026.32           16594.16
WACC: 13.4%           12397.28           13357.98           14548.23

Constraint Check (min WACC - Term Growth across all 9 grid cells): 6.37% (Passes required ≥ 1 percentage-point rule)
Terminal growth (4.0%) is 8.4% below base-case WACC (12.37%), satisfying the required ≥ 3 percentage-point base-case buffer.

--- EV/EBITDA Cross-Check ---
Illustrative EBITDA: INR 1800 million
Applied Multiple: 8.5x
Implied EV (Multiples Method): INR 15300.00 million
Base DCF Valuation: INR 15026.32 million
Comment: The DCF baseline valuation tracks reasonably closely with the 8.5x EV/EBITDA multiple approach, suggesting the cash-flow assumptions and discount rate are broadly consistent with how the market prices comparable businesses on a multiples basis. Any remaining gap between the two estimates is expected, since the DCF is sensitive to the chosen terminal growth rate while the multiple is sensitive to which comparable companies were used to derive the 8.5x figure — neither method is more 'correct' in isolation, which is exactly why they're used together as a cross-check.
```

### DCF Sensitivity Table (3x3 grid, Enterprise Value in INR Millions)

| WACC \ Terminal Growth | 3.0% | 4.0% (base) | 5.0% |
|---|---|---|---|
| **11.4%** | 15,525.45 | 17,150.37 | 19,285.47 |
| **12.4% (base)** | 13,793.12 | 15,026.32 (base case) | 16,594.16 |
| **13.4%** | 12,397.28 | 13,357.98 | 14,548.23 |

- **Base WACC:** 12.37% (CAPM cost of equity on PAYFIN's beta of 1.35, blended
  70/30 with a 6% after-tax cost of debt)
- **Base terminal growth:** 4.0% (8.4 percentage points below base WACC, comfortably
  above the required ≥3pp buffer)
- **Worst-case sensitivity margin:** WACC − terminal growth = 6.37% in the tightest
  grid cell (WACC 11.4%, terminal growth 5.0%) — passes the required ≥1pp floor in
  every one of the 9 cells
- **EV/EBITDA cross-check:** Implied EV of INR 15,300.00 million (8.5x an illustrative
  EBITDA of INR 1,800 million) vs. the DCF base case of INR 15,026.32 million — the
  two independent methods land within ~1.8% of each other.
