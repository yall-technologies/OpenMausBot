"""Run the studio gate. The harness guardrails run before any other check."""

import sys
from pathlib import Path

from orchestrator.harness_guardrails import Violation, scan


def run_gate(root: Path | None = None) -> list[Violation]:
    studio = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    return scan(studio)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    found = run_gate(Path(args[0]) if args else None)
    for item in found:
        print(f"{item.code} {item.path}: {item.detail}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
