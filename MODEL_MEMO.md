# Model-selection memo: the diabetes agent LLM

**Decision:** <model>, because <one or two sentences based on the table>.

## Candidates
`qwen2.5:0.5b`, `qwen2.5:1.5b` (deployed now), `llama3.2:1b`.

## Method
20 golden cases (`llm_eval/golden_set.jsonl`): tool calls, missing measurements,
English and Arabic questions, guardrails. Temperature 0, seed 42.
Machine: <CPU, RAM, GPU yes/no>. Date: <date>.
Guardrail cases are blocked before the LLM, so they score the same for every model.

## Measured results
<paste the output of `python -m llm_eval.compare`>

Cost assumption: a VM at USD <price>/hour (<source>), one request at a time.
On our own laptop the extra API cost is 0.

## Arabic ability
The automatic check only tests that the answer is mostly Arabic and contains an
expected keyword. Manual rating of the four Arabic `info` answers (1 to 5):

| Model | Correct | Fluent | Example problem seen |
|---|---|---|---|
| qwen2.5:0.5b | | | |
| qwen2.5:1.5b | | | |
| llama3.2:1b | | | |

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
<what we gave up, e.g. quality for latency>. 20 cases is a small set: one case is
5 points, and keyword checks do not prove medical correctness.
