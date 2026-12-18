"""Count the ADR 001 population (changes closed in November 2026) without fetching detail."""

import argparse
import json
import logging
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.gerrit import GerritClient, raw_dir

log = logging.getLogger(__name__)

QUERIES = {
    "merged": "status:merged mergedafter:2026-11-01 mergedbefore:2026-12-01",
    "abandoned": "status:abandoned after:2026-11-01 before:2026-12-01",
}


def count_query(client: GerritClient, query: str, cache_dir: Path) -> dict[str, Any]:
    """List one query (no options, so no detail is downloaded) and summarise it."""
    numbers = [c["_number"] for c in client.query_changes(query, page_size=500, cache_dir=cache_dir)]
    log.info("%d changes for %s", len(numbers), query)
    return {
        "query": query,
        "count": len(numbers),
        "first_change": numbers[0] if numbers else None,
        "last_change": numbers[-1] if numbers else None,
    }


def write_log(path: Path, data: dict[str, Any]) -> None:
    """Write the log through a temp file and rename, so a crash leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main(argv: list[str] | None = None, client: GerritClient | None = None) -> int:
    """Count the population and write collection_log.json; reuse it unless --force."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, default=raw_dir() / "listings")
    parser.add_argument("--dry-run", action="store_true", help="print the queries and exit")
    parser.add_argument("--force", action="store_true", help="re-query even if the log exists")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if args.dry_run:
        for name, query in QUERIES.items():
            print(f"{name}: {query}")
        return 0
    log_path = raw_dir() / "collection_log.json"
    if log_path.exists() and not args.force:
        print(log_path.read_text(encoding="utf-8"))
        return 0

    client = client or GerritClient()
    queries = {name: count_query(client, q, args.cache_dir) for name, q in QUERIES.items()}
    total = sum(q["count"] for q in queries.values())
    write_log(log_path, {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "queries": queries,
        "total": total,
        "failed": [],
    })
    print(f"merged:    {queries['merged']['count']}")
    print(f"abandoned: {queries['abandoned']['count']}")
    print(f"total:     {total}")
    print(f"log:       {log_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
