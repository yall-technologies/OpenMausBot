"""Two ideas reach Shown working without writing into each other's folders."""

import subprocess

from orchestrator.lanes import mark_shown
from tests.test_inbox_live import boot, register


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
    finally:
        httpd.shutdown()
