"""
Four-layer analytics dashboard for Paytm Payments & Fraud Analytics.

Run from inside payments_fraud_analytics/ (after generate_data.py):
    python dashboard.py

Produces four saved chart images used by the written interpretations in README.md:
    headline_scorecards.png, trends_layer.png, breakdown_layer.png, details_layer.png

Metric definitions (must match the brief exactly):
- match_rate = (# txns present in BOTH ledger.csv and gateway_export.csv with an
  identical amount_inr AND an identical status) / (total txn count in ledger.csv).
  Missing-in-either, amount-mismatched, and status-mismatched rows all count as NOT matched.
- chargeback_ratio (headline) = count(status == 'chargeback') / count(all txns), platform-wide.
- chargeback_ratio (per-merchant, details layer) = count(that merchant's chargebacks) /
  count(that merchant's txns).
- GMV = sum(amount_inr) over captured (successful) transactions only. This is a stated
  design choice (documented in README.md): GMV reflects value actually processed, not
  value attempted, so failed/chargeback rows are excluded from the GMV sum specifically
  (they are still counted in success-rate and chargeback-ratio, which are count-based).
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib

matplotlib.use("Agg")

ledger = pd.read_csv("ledger.csv", parse_dates=["transaction_time"])
gateway = pd.read_csv("gateway_export.csv", parse_dates=["transaction_time"])
merchants = pd.read_csv("merchants.csv")

TOTAL_TXNS = len(ledger)

# ---------------------------------------------------------------------------
# Headline layer
# ---------------------------------------------------------------------------
gmv_total = ledger.loc[ledger["status"] == "captured", "amount_inr"].sum()
success_rate = (ledger["status"] == "captured").mean() * 100

merged = ledger.merge(
    gateway[["transaction_id", "amount_inr", "status"]],
    on="transaction_id", how="inner", suffixes=("_ledger", "_gw")
)
matched = ((merged["amount_inr_ledger"] == merged["amount_inr_gw"]) &
           (merged["status_ledger"] == merged["status_gw"])).sum()
match_rate = matched / TOTAL_TXNS * 100

chargeback_ratio_headline = (ledger["status"] == "chargeback").mean() * 100

fig, axes = plt.subplots(1, 4, figsize=(16, 3))
scorecards = [
    ("Total GMV", f"₹{gmv_total:,.0f}"),
    ("Success Rate", f"{success_rate:.1f}%"),
    ("Reconciliation Match Rate", f"{match_rate:.1f}%"),
    ("Chargeback Ratio", f"{chargeback_ratio_headline:.2f}%"),
]
for ax, (label, value) in zip(axes, scorecards):
    ax.axis("off")
    ax.text(0.5, 0.6, value, ha="center", va="center", fontsize=22, fontweight="bold")
    ax.text(0.5, 0.15, label, ha="center", va="center", fontsize=11, color="gray")
    ax.add_patch(plt.Rectangle((0.02, 0.02), 0.96, 0.96, fill=False,
                                edgecolor="lightgray", transform=ax.transAxes))
plt.suptitle("Headline Scorecards", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.savefig("headline_scorecards.png", dpi=150)
plt.close()

# ---------------------------------------------------------------------------
# Trends layer: daily GMV and daily chargeback COUNT over the 30-day window
# ---------------------------------------------------------------------------
ledger["date"] = ledger["transaction_time"].dt.date
daily_gmv = ledger[ledger["status"] == "captured"].groupby("date")["amount_inr"].sum()
daily_cb_count = ledger[ledger["status"] == "chargeback"].groupby("date").size()
all_dates = pd.date_range(ledger["date"].min(), ledger["date"].max()).date
daily_gmv = daily_gmv.reindex(all_dates, fill_value=0)
daily_cb_count = daily_cb_count.reindex(all_dates, fill_value=0)

fig, ax1 = plt.subplots(figsize=(12, 4.5))
ax1.plot(all_dates, daily_gmv.values, color="steelblue", label="Daily GMV (INR)")
ax1.set_ylabel("Daily GMV (INR)", color="steelblue")
ax1.tick_params(axis="y", labelcolor="steelblue")
ax1.set_xlabel("Date")
ax2 = ax1.twinx()
ax2.bar(all_dates, daily_cb_count.values, color="firebrick", alpha=0.35, label="Daily Chargeback Count")
ax2.set_ylabel("Daily Chargeback Count", color="firebrick")
ax2.tick_params(axis="y", labelcolor="firebrick")
plt.title("Trends: Daily GMV & Daily Chargeback Count (30-day window)")
fig.autofmt_xdate()
plt.tight_layout()
plt.savefig("trends_layer.png", dpi=150)
plt.close()

# ---------------------------------------------------------------------------
# Breakdown layer: GMV by payment_method, and GMV by category (joined merchants)
# ---------------------------------------------------------------------------
captured = ledger[ledger["status"] == "captured"]
gmv_by_method = captured.groupby("payment_method")["amount_inr"].sum().sort_values(ascending=False)
gmv_by_category = (captured.merge(merchants[["merchant_id", "category"]], on="merchant_id")
                    .groupby("category")["amount_inr"].sum().sort_values(ascending=False))

fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
axes[0].bar(gmv_by_method.index, gmv_by_method.values, color="teal")
axes[0].set_title("GMV by Payment Method")
axes[0].set_ylabel("GMV (INR)")
axes[0].tick_params(axis="x", rotation=30)

axes[1].bar(gmv_by_category.index, gmv_by_category.values, color="darkorange")
axes[1].set_title("GMV by Merchant Category")
axes[1].set_ylabel("GMV (INR)")
axes[1].tick_params(axis="x", rotation=30)
plt.tight_layout()
plt.savefig("breakdown_layer.png", dpi=150)
plt.close()

# ---------------------------------------------------------------------------
# Details layer: Top 10 merchants by txn count, flag chargeback_ratio > 1%
# ---------------------------------------------------------------------------
per_merchant = ledger.merge(merchants[["merchant_id", "merchant_name"]], on="merchant_id").groupby(
    "merchant_name"
).agg(
    txn_count=("transaction_id", "count"),
    chargebacks=("status", lambda s: (s == "chargeback").sum()),
)
per_merchant["chargeback_ratio_pct"] = per_merchant["chargebacks"] / per_merchant["txn_count"] * 100
per_merchant["high_risk_flag"] = per_merchant["chargeback_ratio_pct"].apply(
    lambda r: "⚠ HIGH RISK" if r > 1.0 else ""
)
top10 = per_merchant.sort_values("txn_count", ascending=False).head(10).reset_index()
top10 = top10[["merchant_name", "txn_count", "chargebacks", "chargeback_ratio_pct", "high_risk_flag"]]
top10.columns = ["Merchant", "Txn Count", "Chargebacks", "Chargeback Ratio %", "Flag"]
top10["Chargeback Ratio %"] = top10["Chargeback Ratio %"].round(2)

fig, ax = plt.subplots(figsize=(9, 3.6))
ax.axis("off")
fig.suptitle("Top 10 Merchants by Transaction Count (chargeback ratio > 1% highlighted)",
             fontsize=11, y=0.98)
table = ax.table(cellText=top10.values, colLabels=top10.columns, loc="center", cellLoc="center",
                  bbox=[0, 0, 1, 0.88])
table.auto_set_font_size(False)
table.set_fontsize(9)
# conditional highlighting: red row background for flagged merchants
for row_idx, flagged in enumerate(top10["Flag"] != "", start=1):
    if flagged:
        for col_idx in range(len(top10.columns)):
            table[row_idx, col_idx].set_facecolor("#ffd6d6")
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig("details_layer.png", dpi=150)
plt.close()

print("Headline:", scorecards)
print("\nTop 10 merchants table:\n", top10)
print(f"\nmatch_rate = {match_rate:.2f}%  chargeback_ratio(headline) = {chargeback_ratio_headline:.2f}%")
print("All 4 dashboard images saved.")
