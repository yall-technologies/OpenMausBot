"""One job: run the sample from its doc, and refuse an unsafe submission."""

import subprocess


def review(text: str) -> None:
    lowered = text.lower()
    if "os.system" in lowered or "glpat-" in lowered or "subprocess" in lowered:
        raise RuntimeError("unsafe submission refused")


def build_from_doc(doc: str) -> str:
    command = ""
    for line in doc.splitlines():
        if line.startswith("check:"):
            command = line.split(":", 1)[1].strip()
            break
    if command != "python3 -c \"print('sample ok')\"":
        raise RuntimeError("the sample doc does not name its check")
    done = subprocess.run(["python3", "-c", "print('sample ok')"], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(done.stderr)
    return done.stdout.strip()
