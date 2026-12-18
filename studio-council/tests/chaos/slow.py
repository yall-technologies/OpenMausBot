"""A slow network on a preview."""

from orchestrator.chaos import run_fault


def run(broken: bool = True) -> dict:
    return run_fault("slow", broken)
