"""Claim queued work, keep the lease alive, and send it through bin/omb."""

import argparse
import logging
import signal
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from orchestrator.db.connect import connect
from orchestrator.harness import council_names
from orchestrator.db.database_file import database_file
from orchestrator.db.event_io import release_event
from orchestrator.db.finish_event import finish_event
from orchestrator.db.heartbeat import heartbeat
from orchestrator.db.migrate import apply_all
from orchestrator.db.read_event import read_event
from orchestrator.db.record_dead_letter import record_dead_letter
from orchestrator.db.requeue_event import requeue_event
from orchestrator.states import claim, reclaim
from orchestrator.transport import PROCESS_TIMEOUT, TransportError, send

log = logging.getLogger("studio.daemon")
BOTS = set(council_names()) | {"eng-exec", "qa-exec", "ops-exec"}
MAX_TRIES = 2


def run_once(conn, me: str, now: str, lease_until: str, *, bin_path, message_file=None, bot: str | None = None, timeout: float = PROCESS_TIMEOUT, runner=None, stop=None, heartbeats: list[str] | None = None) -> str | None:
    bot = bot or council_names()[0]
    if bot not in BOTS:
        raise ValueError(f"unknown bot {bot}")
    if stop is not None and stop.is_set():
        return None
    event_id = claim(conn, me, now, lease_until, payload_only=message_file is None)
    if not event_id:
        return None
    beat_stop = threading.Event()
    beater = _start_heartbeat(conn, event_id, now, lease_until, heartbeats, beat_stop)
    try:
        event = read_event(conn, event_id)
        try:
            if event["target_bot"] and event["target_bot"] not in BOTS:
                raise TransportError(2, f"unknown bot {event['target_bot']}")
            thread_id = send(
                conn, event, bin_path=bin_path, message_file=message_file, bot=bot,
                timeout=timeout, finished_at=now, runner=runner, stop=stop,
            )
        except TransportError as exc:
            if stop is not None and stop.is_set():
                release_event(conn, event_id)
                log.info("event %s returned to the queue", event_id)
                return event_id
            log.error("event %s failed exit %s: %s", event_id, exc.code, exc.stderr[-300:])
            _fail_or_retry(conn, event, exc, now)
            return event_id
    finally:
        beat_stop.set()
        if beater is not None:
            beater.join(timeout=1)
    finish_event(conn, event_id, "done", thread_id, 0, now)
    log.info("event %s thread %s", event_id, thread_id)
    return event_id


def serve(conn, stop: threading.Event, me: str, lease_seconds: float, **kwargs) -> None:
    while not stop.is_set():
        now = _stamp(datetime.now(timezone.utc))
        lease = _stamp(datetime.now(timezone.utc) + timedelta(seconds=lease_seconds))
        try:
            reclaim(conn, now)
            ran = run_once(conn, me, now, lease, stop=stop, **kwargs)
        except Exception:
            log.exception("loop recovered and left the row in place")
            stop.wait(0.5)
            continue
        if ran is None:
            stop.wait(0.2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="studio_daemon")
    parser.add_argument("--db", required=True)
    parser.add_argument("--omb", required=True)
    parser.add_argument("--message-file", default=None)
    parser.add_argument("--bot", default=None)
    parser.add_argument("--me", default="daemon")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--no-migrate", action="store_true")
    parser.add_argument("--now")
    parser.add_argument("--lease-until")
    parser.add_argument("--lease-seconds", type=float, default=300)
    parser.add_argument("--timeout", type=float, default=PROCESS_TIMEOUT)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s", stream=sys.stderr)
    if args.bot is None:
        args.bot = council_names()[0]
    if args.bot not in BOTS:
        log.error("unknown bot %s", args.bot)
        return 2
    conn = connect(Path(args.db))
    if not args.no_migrate:
        apply_all(conn, Path(__file__).resolve().parents[1] / "db" / "migrations")
    stop = threading.Event()

    def _stop(signum, _frame):
        log.info("signal %s", signum)
        stop.set()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    kwargs = {"bin_path": args.omb, "message_file": args.message_file, "bot": args.bot, "timeout": args.timeout}
    try:
        if args.loop and not args.once:
            serve(conn, stop, args.me, args.lease_seconds, **kwargs)
            return 0
        now = args.now or _stamp(datetime.now(timezone.utc))
        lease = args.lease_until or _stamp(datetime.now(timezone.utc) + timedelta(seconds=args.lease_seconds))
        reclaim(conn, now)
        run_once(conn, args.me, now, lease, stop=stop, **kwargs)
    except Exception:
        log.exception("daemon stopped on an open failure")
        return 1
    return 0


def _fail_or_retry(conn, event: dict, exc: TransportError, now: str) -> None:
    if int(event["attempt"] or 0) + 1 < MAX_TRIES:
        requeue_event(conn, event["id"], exc.code)
        return
    finish_event(conn, event["id"], "failed", exc.thread_id, exc.code, now)
    record_dead_letter(conn, event["id"], exc.stderr or f"exit {exc.code}", exc.code, now)


def _start_heartbeat(conn, event_id: str, now: str, lease_until: str, stamps: list[str] | None, stop: threading.Event):
    path = database_file(conn)
    if not path:
        return None
    held = _parse(lease_until)
    length = max((held - _parse(now)).total_seconds(), 1.0)
    every = 0.05 if stamps else min(max(length / 3, 0.05), 30.0)
    began = time.monotonic()

    def beat():
        other = connect(Path(path))
        try:
            index = 0
            while not stop.wait(every):
                if stamps:
                    lease = stamps[min(index, len(stamps) - 1)]
                else:
                    lease = _stamp(held + timedelta(seconds=time.monotonic() - began))
                try:
                    heartbeat(other, event_id, lease)
                except LookupError:
                    return
                index += 1
        finally:
            other.close()

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    return thread


def _parse(value: str) -> datetime:
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    raise SystemExit(main())
