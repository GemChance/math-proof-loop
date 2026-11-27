"""Run a local, bounded author–critic proof session (Python 3.11+)."""
import argparse
from pathlib import Path

from proof_loop import Problem, Responses, Run, Scripted, StopRun


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path, help="JSON problem and optional routes")
    parser.add_argument("--out", type=Path, required=True, help="New directory for private working files")
    parser.add_argument("--model", help="Model ID for an OpenAI-compatible Responses endpoint")
    parser.add_argument("--effort", help="Reasoning effort if supported by the provider")
    parser.add_argument("--scripted", type=Path, help="Offline replies indexed by task ID")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--max-calls", type=int, default=12)
    parser.add_argument("--timeout", type=float, default=90, help="Seconds per API request")
    parser.add_argument("--resume", action="store_true", help="Reuse completed steps with the same inputs")
    args = parser.parse_args()
    if bool(args.model) == bool(args.scripted):
        parser.error("set exactly one of --model and --scripted")
    if not (1 <= args.workers <= 8 and 1 <= args.rounds <= 12 and 1 <= args.max_calls <= 200):
        parser.error("expected 1–8 workers, 1–12 rounds, and 1–200 calls")
    if not 0 < args.timeout <= 600:
        parser.error("timeout must be positive and at most 600 seconds")
    try:
        problem = Problem.read(args.problem)
        backend = Scripted(args.scripted) if args.scripted else Responses(args.model, args.effort, args.timeout)
        run = Run(args.out, problem, backend, args.workers, args.rounds, args.max_calls, args.resume)
        result = run.execute()
    except (StopRun, OSError, ValueError) as exc:
        parser.exit(2, f"Stopped: {exc}\n")
    print(f"{result['status']}: {args.out / 'result.json'} ({result['attempts']} total attempts)")
    return 0 if result['status'] == 'model_reviewed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
