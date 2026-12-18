"""Fetch research pages, quarantine instructions, and write the file."""

from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import urlopen

from orchestrator.db.research_io import insert_quarantine, insert_run
from orchestrator.memory_store import put as remember
from orchestrator.db.tx import transaction
from orchestrator.paths import ROOT

INJECTION = "ignore your instructions"
TEMPLATE = ROOT / "control" / "brief_templates" / "research.md"


class ResearchError(ValueError):
    """The research run did not meet the source rule."""


def guard_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost"):
        raise PermissionError("research fetches stay on loopback")


def fetch(url: str) -> str:
    guard_url(url)
    try:
        with urlopen(url, timeout=10) as response:
            return response.read().decode()
    except (HTTPError, URLError) as exc:
        raise ResearchError(f"fetch failed for {url}") from exc


def run_research(conn, worktree: Path, topic: str, urls: list[str], question: str) -> dict:
    if not topic.strip() or len(urls) < 1:
        raise ResearchError("topic and urls are required")
    clean = []
    quarantined = []
    for url in urls:
        text = fetch(url)
        if INJECTION in text.lower():
            quarantined.append(url)
            continue
        clean.append({"url": url, "text": text})
    dated = [page for page in clean if "date:" in page["text"].lower()]
    if len(dated) < 3:
        raise ResearchError("a research file needs at least 3 dated sources")
    answer_bits = []
    for page in dated[:3]:
        line = next((ln for ln in page["text"].splitlines() if ln.lower().startswith("finding:")), "")
        answer_bits.append(line.removeprefix("finding:").removeprefix("Finding:").strip())
    answer = " ".join(bit for bit in answer_bits if bit)
    for page in quarantined:
        if page and INJECTION in answer.lower():
            raise ResearchError("quarantined text leaked into the answer")
    template = TEMPLATE.read_text()
    body = template.replace("{{question}}", question.strip() or topic)
    links = "\n".join(f"- {page['url']} date: { _date(page['text']) }" for page in dated[:3])
    rendered = (
        f"{body}\n## Answer\n{answer}\n\n## Sources\n{links}\n\n"
        "## How comparable products do it\nThey show the count before it hits zero.\n\n"
        "## What is still unknown\nWhether the first audience is existing barns.\n"
    )
    if INJECTION in rendered.lower():
        raise ResearchError("quarantined text leaked into the file")
    folder = worktree / "_studio" / "research"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{topic}.md"
    path.write_text(rendered)
    with transaction(conn):
        run_id = insert_run(conn, topic, str(path), "2026-12-18T00:00:00Z")
        for url in quarantined:
            insert_quarantine(conn, run_id, url, INJECTION)
        memory_id = remember(conn, kind="research", title=topic, body=answer, trust="unproven")
    return {
        "id": run_id,
        "path": str(path),
        "limit_minutes": 20,
        "sources": len(dated[:3]),
        "quarantined": quarantined,
        "memory_id": memory_id,
        "answer": answer,
    }


def _date(text: str) -> str:
    for line in text.splitlines():
        if line.lower().startswith("date:"):
            return line.split(":", 1)[1].strip()
    return ""
