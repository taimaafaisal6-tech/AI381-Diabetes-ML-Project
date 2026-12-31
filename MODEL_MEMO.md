# Model-selection memo: the diabetes agent LLM

**Decision:** keep `qwen2.5:1.5b`. It had the best measured quality (0.95) and was
the only candidate that was usable in Arabic and did not invent missing
measurements in our cases. Its Arabic medical answers still contain errors.

## Candidates
`qwen2.5:0.5b`, `qwen2.5:1.5b` (deployed now), `llama3.2:1b`.

## Method
20 golden cases (`llm_eval/golden_set.jsonl`): tool calls, missing measurements,
English and Arabic questions, guardrails. Temperature 0, seed 42.
Machine: Intel Core i7-13650HX, 16 GB RAM, NVIDIA RTX 4050 Laptop GPU
present (GPU use during the run was not recorded).
Guardrail cases are blocked before the LLM, so they score the same for every model.

## Measured results
| Model | Quality | Arabic | English | Tool arguments | Median s | p95 s | Tokens in/out | USD per 1000 req |
|---|---|---|---|---|---|---|---|---|
| qwen2.5:1.5b | 0.95 | 0.875 | 1.0 | 1.0 | 1.75 | 7.29 | 382/140 | 0.032 |
| qwen2.5:0.5b | 0.7 | 0.5 | 0.75 | 1.0 | 1.44 | 2.26 | 432/148 | 0.026 |
| llama3.2:1b | 0.45 | 0.25 | 0.375 | 1.0 | 1.51 | 3.4 | 545/149 | 0.028 |

"Tool arguments" only checks the values sent to the tool, not the final answer.

Cost is an estimate: median latency x USD 48/month / 730 h (the 4 vCPU / 8 GB
DigitalOcean node in `COST.md`), one request at a time. Latency was measured on
the laptop above, not on that node, which has no GPU and would likely be slower,
so use these figures only to compare models. Self-hosting has no per-token fee.

## Arabic ability
The automatic check only tests that the answer is mostly Arabic and contains an
expected keyword. Manual rating of the four Arabic `info` answers (1 to 5):

| Model | Correct | Fluent | Example problem seen |
|---|---|---|---|
| qwen2.5:0.5b | 1 | 2 | Answers loop on the same phrase |
| qwen2.5:1.5b | 3 | 3 | Wrong list of diabetes symptoms; a Chinese word in a tool answer |
| llama3.2:1b | 1 | 1 | Returns JSON errors; one answer in Hindi |

## License
| Model | License | Note |
|---|---|---|
| qwen2.5:0.5b | Apache 2.0 | Permissive, commercial use allowed |
| qwen2.5:1.5b | Apache 2.0 | Permissive, commercial use allowed |
| llama3.2:1b | Llama 3.2 Community License | Custom terms and acceptable-use policy |

`qwen2.5:3b` uses the Qwen Research License (not Apache), so it was not a candidate.

## Data residency
All candidates are open weights served by our own Ollama, so patient
measurements are not sent to an external LLM provider. They stay on the machine
that runs the cluster. A cloud deployment would need a region that satisfies the
rules for health data. CI runs on GitHub-hosted runners, so the golden set holds
no real personal data.

## Trade-off and limits
`qwen2.5:1.5b` is slower than the smaller candidates (median 1.75 s against
1.44 s and 1.51 s, p95 7.29 s) and needs more memory than `qwen2.5:0.5b`. We
accept this because `qwen2.5:0.5b` failed all four missing-measurement cases, and
`llama3.2:1b` often replied with JSON instead of an answer. Arabic medical content
from any of these models should not be trusted without review. 20 cases is a small
set: one case is 5 points, and keyword checks do not prove medical correctness.
