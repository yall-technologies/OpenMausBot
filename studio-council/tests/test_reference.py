"""The engineering brief names the reference app paths."""

from orchestrator.reference_brief import engineering_brief
from orchestrator.studio import ROOT


def test_next_brief_names_the_reference_paths():
    brief = engineering_brief("a barn list")
    assert brief["reuse"] == ["web/app/(app)/barn/", "web/lib/barn/", "web/components/barn/"]
    assert (ROOT / "control" / "reference_app.json").exists()
