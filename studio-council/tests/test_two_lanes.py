"""Two ideas reach Shown working without writing into each other's folders."""

import subprocess

from orchestrator.lanes import load_lanes, mark_shown, request_width
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call, register


def _commit(tree, slug: str, text: str) -> None:
    folder = tree / slug
    folder.mkdir()
    (folder / "note.txt").write_text(text)
    subprocess.check_call(["git", "-C", str(tree), "add", slug], stdout=subprocess.DEVNULL)
    subprocess.check_call(
        ["git", "-C", str(tree), "-c", "user.email=studio@example.com", "-c", "user.name=Studio", "commit", "-m", slug],
        stdout=subprocess.DEVNULL,
    )


def test_two_lanes_stay_inside_their_slugs(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        register(base, "haybarn", "alpha hay barn supplies")
        register(base, "vetshots", "bravo vet records shots")
        hay = studio.worktrees / "haybarn"
        vet = studio.worktrees / "vetshots"
        _commit(hay, "haybarn", "hay")
        _commit(vet, "vetshots", "vet")
        assert mark_shown(studio.control, hay, "haybarn") == ["haybarn/note.txt"]
        assert mark_shown(studio.control, vet, "vetshots") == ["vetshots/note.txt"]
        assert studio.control.workspace("haybarn")["state"] == "Shown working"
        assert studio.control.workspace("vetshots")["state"] == "Shown working"
        (vet / "haybarn").mkdir()
        (vet / "haybarn" / "sneak.txt").write_text("no")
        subprocess.check_call(["git", "-C", str(vet), "add", "haybarn"], stdout=subprocess.DEVNULL)
        subprocess.check_call(
            ["git", "-C", str(vet), "-c", "user.email=studio@example.com", "-c", "user.name=Studio", "commit", "-m", "cross"],
            stdout=subprocess.DEVNULL,
        )
        try:
            mark_shown(studio.control, vet, "vetshots")
            raised = False
        except ValueError:
            raised = True
        assert raised
        first = call(base, "POST", "/api/lanes/claim", {"slug": "haybarn", "now": NOW})
        second = call(base, "POST", "/api/lanes/claim", {"slug": "vetshots", "now": NOW})
        third = call(base, "POST", "/api/lanes/claim", {"slug": "extra", "now": NOW})
        assert first[0] == 200 and second[0] == 200
        assert first[1]["lane"] == 1 and second[1]["lane"] == 2
        assert third[0] == 409 and "lane limit" in third[1]["error"]
        lanes = load_lanes(ROOT / "control" / "lanes.json")
        assert lanes["hands"] == 2 and lanes["hard_max"] == 3
        bad_lanes = tmp_path / "lanes.json"
        bad_lanes.write_text('{"hands": 4, "hard_max": 4}')
        try:
            load_lanes(bad_lanes)
            bad_file = False
        except ValueError as exc:
            bad_file = "above 3" in str(exc)
        assert bad_file
        try:
            request_width(4)
            refused = False
        except ValueError as exc:
            refused = "above 3" in str(exc)
        assert refused
    finally:
        httpd.shutdown()
