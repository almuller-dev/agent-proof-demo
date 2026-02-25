# Agent Proof Demo

A small, auditable tool-using agent with deterministic CI.

## Features
- Tool registry: `web_fetch`, `calculator`, `safe_shell`
- Policy gating: max tool calls, GET-only web fetch, shell allowlist
- Artifacts per run:
  - `audit.jsonl` (step-by-step events)
  - `proof.md` (human-readable proof)
  - `result.json` (structured output)

## Local run (mock, deterministic)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
python -m agent.main --scenario scenarios/web_summary.yml --mode mock
```

## Live mode (optional)
```bash
export OPENAI_API_KEY="..."
python -m agent.main --scenario scenarios/web_summary.yml --mode openai
```

## CI
- Always: lint + unit tests (mock mode)
- Always: generate and upload mock `audit.jsonl`, `proof.md`, and `result.json` as workflow artifacts
- Optional: live scenario run if `OPENAI_API_KEY` is set as a GitHub secret
