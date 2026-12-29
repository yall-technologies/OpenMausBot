"""Where the running studio keeps its database, files and proxy key."""

import os
import secrets
import time
from pathlib import Path

from orchestrator.db.connect import connect
from orchestrator.db.migrate import apply_all
from orchestrator.paths import ROOT, load_paths

MIGRATIONS = ROOT / "db" / "migrations"


def load_env(path: Path = ROOT / ".env") -> None:
    if not path.is_file():
        return
    for name, value in load_paths(path).items():
        os.environ.setdefault(name, value.strip("\"'"))


def home(raw: str | Path | None = None) -> Path:
    chosen = raw or os.environ.get("STUDIO_HOME") or Path.home() / ".studio-council"
    folder = Path(chosen).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    return folder


def tracker(folder: Path) -> Path:
    return folder / "tracker.db"


def migrate(db: Path) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db)
    try:
        apply_all(conn, MIGRATIONS)
    finally:
        conn.close()


def proxy_key(folder: Path) -> str:
    given = os.environ.get("STUDIO_PROXY_KEY", "").strip()
    if given:
        return given
    path = folder / "proxy.key"
    if not path.is_file():
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(handle, "w") as out:
            out.write(secrets.token_urlsafe(32))
    return path.read_text().strip()


def stamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
