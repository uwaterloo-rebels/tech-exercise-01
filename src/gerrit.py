"""HTTP client for the public, anonymous Gerrit REST API of OpenDev.

This is the only module in the repository that talks to the network
(architecture §2.1). Every response is saved byte for byte under the raw
directory so that all later stages run offline (§3.3, ADR 004).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import requests

log = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://review.opendev.org"
DEFAULT_USER_AGENT = (
    "rebels-tech-exercise-01 (+https://github.com/uwaterloo-rebels/tech-exercise-01)"
)
XSSI_PREFIX = ")]}'"
MAX_ATTEMPTS = 5
BACKOFF_BASE = 2.0


class GerritError(RuntimeError):
    """Raised when a request still fails after every retry."""

    def __init__(self, url: str, status: int | None, message: str = "") -> None:
        super().__init__(f"{url} failed (last status: {status}) {message}".strip())
        self.url = url
        self.status = status


def raw_dir() -> Path:
    """Return the raw data directory: DATA_RAW_DIR, or data/raw by default.

    Exists so raw data can live on another drive (§3.3) and every script
    resolves it the same way. It never creates the directory.
    """
    return Path(os.environ.get("DATA_RAW_DIR") or "data/raw")


def strip_xssi(text: str) -> str:
    """Remove Gerrit's anti-XSSI prefix `)]}'` from a response body.

    Gerrit prepends it to every JSON response so a browser cannot execute
    the body as a script; it must go before json.loads can parse the rest.
    """
    if text.startswith(XSSI_PREFIX):
        return text[len(XSSI_PREFIX):].lstrip("\r\n")
    return text


def _write_atomic(dest: Path, body: bytes) -> None:
    """Write body to dest through a temporary file so a crash leaves no partial file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_bytes(body)
    os.replace(tmp, dest)


class GerritClient:
    """Polite, retrying, caching client for one Gerrit instance."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        delay: float = 0.5,
        timeout: float = 60.0,
    ) -> None:
        """Create a client; the delay between calls keeps the load on OpenDev low."""
        self.base_url = base_url.rstrip("/")
        self.delay = delay
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["User-Agent"] = (
            os.environ.get("GERRIT_USER_AGENT") or DEFAULT_USER_AGENT
        )

    def get_json(
        self,
        path: str,
        params: dict[str, Any] | list[tuple[str, Any]] | None = None,
        dest: Path | None = None,
    ) -> Any:
        """GET a JSON resource, using dest as a cache and retrying transient failures.

        The cache makes collection idempotent: an interrupted run resumes by
        skipping files that already exist (§2.6). Retries with exponential
        backoff absorb 429/5xx, network errors and HTML pages served under load.
        """
        if dest is not None and dest.exists():
            return json.loads(strip_xssi(dest.read_text(encoding="utf-8")))

        url = f"{self.base_url}/{path.lstrip('/')}"
        status: int | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = BACKOFF_BASE**attempt
            start = time.monotonic()
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                status = resp.status_code
                log.info("GET %s %s %.2fs", path, status, time.monotonic() - start)
                if status == 429 or status >= 500:
                    wait = _retry_after(resp, wait)
                    raise _Retryable(f"HTTP {status}")
                if status >= 400:
                    raise GerritError(url, status)
                # Gerrit always serves UTF-8; decode explicitly instead of trusting
                # requests' charset guess, and keep the exact bytes for the raw file.
                body = resp.content
                data = json.loads(strip_xssi(body.decode("utf-8")))
            except (requests.ConnectionError, requests.Timeout, _Retryable, ValueError) as exc:
                if attempt == MAX_ATTEMPTS:
                    raise GerritError(url, status, str(exc)) from exc
                log.warning("Retry %d/%d for %s in %.0fs: %s", attempt, MAX_ATTEMPTS - 1, path, wait, exc)
                time.sleep(wait)
                continue
            finally:
                time.sleep(self.delay)
            if dest is not None:
                _write_atomic(dest, body)
            return data
        raise GerritError(url, status)  # unreachable; keeps type checkers happy

    def query_changes(
        self,
        query: str,
        options: Iterable[str] = (),
        page_size: int = 500,
        cache_dir: Path | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Yield every change matching a Gerrit query, page by page.

        Gerrit caps each response, so pages are walked with the S offset until
        the last item lacks `_more_changes`. Pages are cached by URL hash so a
        rerun replays the same listing without the network.
        """
        opts = list(options)
        start = 0
        while True:
            params: list[tuple[str, Any]] = [("q", query), ("n", page_size), ("S", start)]
            params += [("o", o) for o in opts]
            dest = None
            if cache_dir is not None:
                url = requests.Request("GET", f"{self.base_url}/changes/", params=params).prepare().url
                dest = cache_dir / f"{hashlib.sha1(str(url).encode()).hexdigest()}.json"
            page = self.get_json("/changes/", params=params, dest=dest)
            yield from page
            if not page or not page[-1].get("_more_changes"):
                return
            start += len(page)

    def get_change(self, change_number: int, options: Iterable[str] = (), dest: Path | None = None) -> Any:
        """Fetch one change with the requested `o=` options (e.g. ALL_REVISIONS)."""
        return self.get_json(f"/changes/{change_number}", params=[("o", o) for o in options], dest=dest)

    def get_comments(self, change_number: int, dest: Path | None = None) -> Any:
        """Fetch the published inline comments of a change, keyed by file path."""
        return self.get_json(f"/changes/{change_number}/comments", dest=dest)


class _Retryable(Exception):
    """Internal marker for a retryable HTTP status."""


def _retry_after(resp: requests.Response, default: float) -> float:
    """Return the Retry-After delay in seconds when the server sent one."""
    value = resp.headers.get("Retry-After", "")
    try:
        return max(float(value), 0.0)
    except ValueError:
        return default
