# Part 3: AI-Augmented FinTech Advisory & Blockchain Risk

## Overview
This module implements the AI advisory agent, NLP disclosure signal extractor, multi-agent stock debate simulator, DCF valuation model, and crypto/blockchain risk assessment.

## Execution Instructions
All scripts run in offline deterministic evaluation mode (`MOCK_LLM=1`):

1. **Portfolio Advisory Agent:**
   `python advisory_agent.py`
2. **Disclosure Signal Extraction:**
   `python extract_disclosure.py`
3. **Multi-Agent Stock Debate:**
   `python debate.py`
4. **DCF Valuation Engine:**
   `python dcf_calculator.py`

All recorded example run transcripts for the above (all 5 investor advisory runs, all
6 disclosure extraction runs, the debate demo, and the DCF sensitivity table) are
captured — from an actual execution of the committed scripts, not hand-typed — in
[`run_outputs.md`](run_outputs.md). Every run was made with `MOCK_LLM` left at its
default (unset / effectively `1`); no network or LLM API calls were made anywhere in
this part.

## Advisory Agent Escalation Output
`run_advisory_agent(...)` in `advisory_agent.py` now returns a structured result dict
on every call (not just printed text), containing `investor_id`, `risk_tolerance`,
`tickers`, `weights`, `expected_portfolio_return`, `portfolio_variance`,
`portfolio_std_dev`, `escalation_status` (`"FINALIZED"` or
`"ESCALATED_TO_HUMAN_ADVISOR"`), and `narrative`. This holds on both the
auto-finalized path and the escalated path, so a human advisor reviewing an
escalated case has every computed number available programmatically, not just a
printed message.

