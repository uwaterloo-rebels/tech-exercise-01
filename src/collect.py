"""Collection driver: download detail and inline comments for every change.

Robot comments are not collected: OpenDev runs Gerrit 3.13, which removed them
(/robotcomments answers 404 "robot comments unsupported").

Idempotency: every response is written once to raw_dir() (ADR 004) and a fetch is
skipped when its destination file already exists, so an interrupted run resumes with
no repeated network calls. Listing pages come from the cache count_population.py filled.

Checkpoint: every 50 changes (and on exit) collection_log.json is rewritten atomically
with the collected count, the failed changes and a timestamp, so the log reflects
progress even if the process dies. A failure on one change is logged and skipped (§2.6).
"""

import argparse
import json
import logging
import os
import sys
import time
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # allow `python src/collect.py` (watchdog) as well as `-m src.collect`
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gerrit import GerritClient, GerritError, raw_dir

log = logging.getLogger("collect")

DETAIL_OPTIONS = (
    "ALL_REVISIONS", "MESSAGES", "DETAILED_LABELS", "DETAILED_ACCOUNTS", "ALL_FILES", "CURRENT_COMMIT",
)
CHECKPOINT_EVERY = 50


def hms(seconds: float) -> str:
    """Format seconds as HH:MM:SS for progress lines."""
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    """Write JSON through a temp file and rename, so a crash leaves no partial log."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def population(client: GerritClient, queries: dict[str, Any], cache_dir: Path) -> Iterator[int]:
    """Yield each change number once, in the same listing order and cache as count_population.py."""
    seen: set[int] = set()
    for q in queries.values():
        for change in client.query_changes(q["query"], page_size=500, cache_dir=cache_dir):
            if change["_number"] not in seen:
                seen.add(change["_number"])
                yield change["_number"]


def collect_change(client: GerritClient, n: int, root: Path) -> bool:
    """Fetch the two resources of one change, skipping files that exist. True if any call was made."""
    targets = [
        (root / "changes" / f"{n}.json", lambda d: client.get_change(n, DETAIL_OPTIONS, dest=d)),
        (root / "comments" / f"{n}.json", lambda d: client.get_comments(n, dest=d)),
    ]
    fetched = False
    for dest, fetch in targets:
        if not dest.exists():
            fetch(dest)
            fetched = True
    return fetched


def run(args: argparse.Namespace, client: GerritClient) -> int:
    """Collect the population; return 0 once every selected change was attempted."""
    root = raw_dir()
    log_path = root / "collection_log.json"
    state = json.loads(log_path.read_text(encoding="utf-8"))
    queries = {k: v for k, v in state["queries"].items() if args.status in (None, k)}
    total = sum(q["count"] for q in queries.values())
    if args.limit is not None:
        total = min(total, args.limit)
    numbers: Iterable[int] = population(client, queries, args.cache_dir)
    if args.change:  # manual/debug mode: exactly these changes, no listing
        numbers = list(dict.fromkeys(args.change))
        total = len(numbers)

    failed: list[dict[str, Any]] = []
    done = fetched = 0
    fetch_seconds = 0.0
    start = time.monotonic()

    def checkpoint() -> None:
        state.update(collected=done - len(failed), failed=failed,
                     last_updated=datetime.now(UTC).isoformat(timespec="seconds"))
        write_json_atomic(log_path, state)

    try:
        for n in numbers:
            if done >= total:
                break
            t0 = time.monotonic()
            try:
                if collect_change(client, n, root):
                    fetched += 1
                    fetch_seconds += time.monotonic() - t0
            except GerritError as exc:
                failed.append({"change": n, "error": str(exc)})
                log.warning("change %d failed: %s", n, exc)
            done += 1
            if done % CHECKPOINT_EVERY == 0:
                eta = (fetch_seconds / fetched if fetched else 0.0) * (total - done)
                log.info("collected %d/%d (%.1f%%), %d failed, ETA %s",
                         done, total, 100 * done / total, len(failed), hms(eta))
                checkpoint()
    finally:
        checkpoint()

    log.info("DONE total=%d collected=%d failed=%d elapsed=%s",
             total, done - len(failed), len(failed), hms(time.monotonic() - start))
    return 0


def main(argv: list[str] | None = None, client: GerritClient | None = None) -> int:
    """Parse arguments and run the collection; exit 1 on any unhandled error."""
    parser = argparse.ArgumentParser(description="Collect raw Gerrit data for the population (ADR 001).")
    parser.add_argument("--limit", type=int, help="collect only the first N changes")
    parser.add_argument("--delay", type=float, default=0.5, help="pause between requests (s)")
    parser.add_argument("--status", choices=("merged", "abandoned"), help="collect one subset only")
    parser.add_argument("--change", type=int, nargs="+", metavar="N",
                        help="collect only these change numbers (debugging; ignores --limit/--status)")
    parser.add_argument("--cache-dir", type=Path, default=raw_dir() / "listings")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("src.gerrit").setLevel(logging.WARNING)
    try:
        return run(args, client or GerritClient(delay=args.delay))
    except Exception:
        log.exception("collection aborted")
        return 1


if __name__ == "__main__":
    sys.exit(main())
