import os
import json
from disclosure_snippets import DISCLOSURE_SNIPPETS

MOCK_LLM = int(os.environ.get("MOCK_LLM", 1))

def extract_signals(snippet: str) -> dict:
    # MOCK MODE: Graded baseline using deterministic keyword rules
    if MOCK_LLM == 1:
        snippet_lower = snippet.lower()
        risk_flags = []

        # 1. Detect Risk Flags
        if "litigation" in snippet_lower:
            risk_flags.append("litigation")
        if "regulatory" in snippet_lower:
            risk_flags.append("regulatory")
        if "customer" in snippet_lower and "percent of" in snippet_lower:
            risk_flags.append("customer concentration")

        # 2. Detect Hedging
        hedging_keywords = ["assuming", "cautiously", "visibility"]
        hedging_detected = any(keyword in snippet_lower for keyword in hedging_keywords)

        # 3. Classify Sentiment
        if "confident" in snippet_lower or "approved" in snippet_lower:
            sentiment = "confident"
        elif hedging_detected:
            sentiment = "cautious"
        else:
            sentiment = "neutral"

        return {
            "risk_flags": risk_flags,
            "hedging_detected": hedging_detected,
            "sentiment": sentiment
        }

print("--- Disclosure Extraction Results ---")
for snippet in DISCLOSURE_SNIPPETS:
    result = extract_signals(snippet)
    # Extract just the doc_ID for cleaner printing
    doc_id = snippet.split(":")[0]
    print(f"\n{doc_id}:")
    print(json.dumps(result, indent=2))
