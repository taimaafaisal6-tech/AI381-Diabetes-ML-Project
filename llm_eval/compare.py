"""Build the comparison table for the memo from llm_eval/results/*.json.

    python -m llm_eval.compare --vm-usd-per-hour 0.10
"""

import argparse
import json
from pathlib import Path

RESULTS = Path(__file__).parent / "results"


def cost_per_1000(latency_s: float, usd_per_hour: float) -> float:
    """Compute cost of 1000 sequential requests on a rented machine."""
    return round(1000 * latency_s / 3600 * usd_per_hour, 4)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vm-usd-per-hour", type=float, required=True)
    parser.add_argument("--memo", help="memo file whose table gets filled")
    args = parser.parse_args()
    price = args.vm_usd_per_hour

    rows = ["| Model | Quality | Arabic | English | Tool calls | Median s "
            "| p95 s | Tokens in/out | USD per 1000 req |",
            "|---|---|---|---|---|---|---|---|---|"]
    for path in sorted(RESULTS.glob("*.json")):
        s = json.loads(path.read_text(encoding="utf-8"))["summary"]
        rows.append(
            f"| {s['model']} | {s['score']} | {s['arabic_score']} "
            f"| {s['english_score']} | {s['tool_score']} "
            f"| {s['median_latency_s']} | {s['p95_latency_s']} "
            f"| {s['avg_prompt_tokens']}/{s['avg_completion_tokens']} "
            f"| {cost_per_1000(s['median_latency_s'], price)} |")
    table = "\n".join(rows)
    print(table)

    if args.memo:
        memo = Path(args.memo)
        text = memo.read_text(encoding="utf-8")
        mark = "<paste the output of `python -m llm_eval.compare`>"
        if mark in text:
            text = text.replace(mark, table).replace("<price>", str(price))
            memo.write_text(text, encoding="utf-8")
        else:
            print("Memo table already filled; not changed.")


if __name__ == "__main__":
    main()
