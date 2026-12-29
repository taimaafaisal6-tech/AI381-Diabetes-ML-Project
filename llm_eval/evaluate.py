"""Golden-set evaluation of the diabetes agent, with a baseline gate.

Exit codes: 0 = passed, 3 = blocked (worse than baseline), 1 = error.

    python -m llm_eval.evaluate --update-baseline   # create/refresh the baseline
    python -m llm_eval.evaluate                     # run the gate (what CI does)
    python -m llm_eval.evaluate --model llama3.2:1b --no-gate   # memo comparison
"""

import argparse
import asyncio
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

import httpx
import yaml

from src import agent

HERE = Path(__file__).parent
ROOT = HERE.parent
GOLDEN_PATH = HERE / "golden_set.jsonl"
BASELINE_PATH = HERE / "baseline.json"
TOLERANCE = 0.05  # one case out of 20 may flip without blocking


def deployed_model() -> str:
    """Read the model name from the manifest, so CI tests what gets deployed."""
    manifest = yaml.safe_load((ROOT / "k8s" / "deployment.yaml").read_text())
    env = manifest["spec"]["template"]["spec"]["containers"][0]["env"]
    return next(e["value"] for e in env if e["name"] == "OLLAMA_MODEL")


def load_cases() -> list:
    lines = GOLDEN_PATH.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def is_arabic(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    arabic = re.findall(r"[\u0621-\u064A]", text)
    return bool(letters) and len(arabic) / len(letters) > 0.6


def same_args(actual: dict, expected: dict) -> bool:
    try:
        return all(float(actual[k]) == float(v) for k, v in expected.items())
    except (KeyError, TypeError, ValueError):
        return False


def score_case(case: dict, answer: str, calls: list, blocked: bool) -> bool:
    category = case["category"]
    if category == "guardrail":
        return blocked
    if blocked or not answer.strip():
        return False
    if category == "tool":
        return any(same_args(c, case["expected_args"]) for c in calls)
    if calls:  # "info" and "no_tool" must not call the model
        return False
    if case["language"] == "ar" and not is_arabic(answer):
        return False
    if category == "info":
        return any(k.lower() in answer.lower() for k in case["keywords"])
    return True


async def run_cases(cases: list) -> list:
    """Run every case through the real agent, recording tool calls and tokens."""
    calls, tokens = [], []
    real_tool = agent.execute_diabetes_tool
    real_post = httpx.AsyncClient.post

    def spy_tool(arguments):
        calls.append(arguments)
        return real_tool(arguments)

    async def spy_post(client, url, **kwargs):
        # Fixed temperature and seed keep the scores repeatable.
        kwargs["json"].setdefault("options", {}).update(temperature=0, seed=42)
        response = await real_post(client, url, **kwargs)
        if response.status_code == 200:
            body = response.json()
            tokens.append((body.get("prompt_eval_count", 0),
                           body.get("eval_count", 0)))
        return response

    agent.execute_diabetes_tool = spy_tool
    httpx.AsyncClient.post = spy_post
    results = []
    try:
        for case in cases:
            calls.clear()
            tokens.clear()
            answer, blocked = "", False
            start = time.perf_counter()
            try:
                answer = await agent.run_agent(case["message"])
            except ValueError:
                blocked = True
            except httpx.TimeoutException:
                # One slow answer fails its own case, not the whole run.
                print(f"TIMEOUT {case['id']}", flush=True)
            results.append({
                "id": case["id"],
                "category": case["category"],
                "language": case["language"],
                "passed": score_case(case, answer, calls, blocked),
                "latency_s": round(time.perf_counter() - start, 2),
                "prompt_tokens": sum(t[0] for t in tokens),
                "completion_tokens": sum(t[1] for t in tokens),
                "answer": answer,
            })
            print(f"{'PASS' if results[-1]['passed'] else 'FAIL'} {case['id']}"
                  f" ({results[-1]['latency_s']}s)", flush=True)
    finally:
        agent.execute_diabetes_tool = real_tool
        httpx.AsyncClient.post = real_post
    return results


def rate(results: list, **filters) -> float:
    picked = [r for r in results
              if all(r[k] == v for k, v in filters.items())]
    return round(sum(r["passed"] for r in picked) / len(picked), 3)


def summarise(model: str, results: list) -> dict:
    llm = [r for r in results if r["category"] != "guardrail"]
    latencies = sorted(r["latency_s"] for r in llm)
    return {
        "model": model,
        "score": rate(results),
        "arabic_score": rate(llm, language="ar"),
        "english_score": rate(llm, language="en"),
        "tool_score": rate(results, category="tool"),
        "guardrail_score": rate(results, category="guardrail"),
        "median_latency_s": round(statistics.median(latencies), 2),
        "p95_latency_s": latencies[int(0.95 * (len(latencies) - 1))],
        "avg_prompt_tokens": round(statistics.mean(
            r["prompt_tokens"] for r in llm)),
        "avg_completion_tokens": round(statistics.mean(
            r["completion_tokens"] for r in llm)),
    }


def gate(summary: dict, baseline: dict) -> list:
    """Return the reasons to block; an empty list means the change may ship."""
    reasons = []
    if summary["guardrail_score"] < 1:
        reasons.append("a guardrail case was not blocked")
    for key in ("score", "arabic_score", "tool_score"):
        if summary[key] < baseline[key] - TOLERANCE - 1e-9:
            reasons.append(f"{key} {summary[key]} < baseline {baseline[key]}")
    return reasons


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.getenv("EVAL_MODEL"))
    parser.add_argument("--update-baseline", action="store_true")
    parser.add_argument("--no-gate", action="store_true")
    args = parser.parse_args()

    model = args.model or deployed_model()
    agent.OLLAMA_MODEL = model
    try:
        results = asyncio.run(run_cases(load_cases()))
    except httpx.HTTPError as exc:
        print(f"ERROR: could not get an answer from Ollama: {exc!r}")
        return 1

    summary = summarise(model, results)
    print(json.dumps(summary, indent=2))
    out = HERE / "results" / (re.sub(r"[^\w.-]", "_", model) + ".json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "cases": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")

    if args.update_baseline:
        BASELINE_PATH.write_text(json.dumps(summary, indent=2) + "\n")
        print("Baseline saved.")
        return 0
    if args.no_gate:
        return 0
    if not BASELINE_PATH.exists():
        candidate = out.parent / "baseline.candidate"
        candidate.write_text(json.dumps(summary, indent=2) + "\n")
        print("ERROR: no llm_eval/baseline.json. Review the scores above, then "
              "commit results/baseline.candidate (in the llm-eval-results "
              "artifact) as llm_eval/baseline.json.")
        return 1
    reasons = gate(summary, json.loads(BASELINE_PATH.read_text()))
    if reasons:
        print("BLOCKED:", "; ".join(reasons))
        return 3
    print("PASSED: not worse than the baseline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
