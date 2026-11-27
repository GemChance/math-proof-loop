# Math Proof Loop

Math Proof Loop is a small reproducible author–critic workflow. Several calls independently explore one mathematical problem. One author assembles and revises the argument. A final reviewer gets the original statement and the final draft in a fresh request.

Run the scripted example on Python 3.11+ on macOS or Linux:

```bash
python3 main.py examples/sqrt2.json --scripted examples/sqrt2-scripted.json --out runs/demo
python3 -m unittest discover -s tests -v
```

The scripted author initially omits half of a parity argument, then revises it after criticism. Inspect `runs/demo/steps/` and `runs/demo/result.json`.

For a research-scale example, see the [AI quality payments benchmark](../examples/quality-payment/). The case asks when an AI platform's optimal payment raises original output while lowering website profits. It includes the benchmark input, a proof and run report in Chinese, and Lean and SymPy checks. The report records the independent agent results and where the public runner stalled.

For a live run, set `MATH_PROOF_API_KEY` in your local environment. Set the optional `MATH_PROOF_BASE_URL` to the `/v1` base of an HTTPS Responses-compatible gateway.

```bash
python3 main.py examples/sqrt2.json --model YOUR_MODEL --out runs/live --max-calls 9
```

Use `--resume` with the same parameters to reuse recorded results. The call budget counts attempts, including failures. Run directories contain problem content and model outputs, so keep them private when working on unpublished problems.

The `model_reviewed` status records two model reviews of the same version. The separately supplied Lean example checks the mathematical statement against Mathlib. The example is a single known theorem and provides a workflow check. See the [reproduction record](reproduction.md) for commands and evidence.
