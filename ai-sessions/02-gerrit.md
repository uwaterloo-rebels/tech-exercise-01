Create src/gerrit.py, the only module in this repository that talks to HTTP.Context: .engineering/architecture/02-application-architecture.md (sections 2.1,2.4 and 2.6) and 03-data-architecture.md (sections 3.1 and 3.3). The target is thepublic, anonymous Gerrit REST API of https://review.opendev.org.

Requirements:

1. A single `GerritClient` class with a base URL (default https://review.opendev.org), a configurable delay between requests (default 0.5 s), a request timeout (default 60 s), and a `requests.Session` whose User-Agent is read from the environment variable GERRIT_USER_AGENT, with the default "rebels-tech-exercise-01 (+https://github.com/uwaterloo-rebels/tech-exercise-01)". Never hard-code an e-mail address.

2. `get_json(path, params=None, dest=None)`:
- builds the URL, strips Gerrit's anti-XSSI prefix `)]}'` (the first line of every JSON response) before decoding;
- if `dest` (a pathlib.Path) is given and the file exists, reads and returns it without any network call;
- otherwise fetches, writes the raw response body unchanged to `dest` (creating parent directories, writing to a temporary file and renaming so a crash never leaves a half-written file), then returns the decoded JSON;
- retries on HTTP 429, 5xx, connection errors, timeouts and on responses that are not valid JSON (the server sometimes returns HTML under load): 5 attempts, exponential backoff 2, 4, 8, 16, 32 seconds, honouring a Retry-After header when present; after the last attempt raises a `GerritError` carrying the URL and the last status;
- sleeps `delay` seconds after every real network call (not after cache hits).

3. `query_changes(query, options=(), page_size=500, cache_dir=None)`: a generator over all changes matching a Gerrit query string, paginating with the `S` offset parameter and stopping when the last item of a page lacks `_more_changes`. Each page is cached under `cache_dir / f"{sha1(url)}.json"` when `cache_dir` is given. `options` are the `o=` values (e.g. ALL_REVISIONS).

4. Thin wrappers that build the right paths and delegate to `get_json`: `get_change(change_number, options, dest)`, `get_comments(change_number, dest)`, `get_robot_comments(change_number, dest)`. Use `/changes/{number}/detail` is NOT required: `/changes/{number}?o=...` with the options is enough.

5. Logging through the standard `logging` module: one INFO line per network call (method, path, status, elapsed), one WARNING per retry. No JSON bodies in the log.

6. Resolve the raw directory from the environment variable DATA_RAW_DIR (default `data/raw`) in a small helper `raw_dir()` that other scripts will import. Do not create any directory at import time.

7. Pure standard library plus `requests`. Python 3.11+. Type hints and a short docstring on every public function explaining what it does and why the mechanism exists (cache, retry, prefix). Keep the module under ~200 lines.

8. Add tests/test_gerrit.py with fixture-based unit tests that do not touch the network: stripping of the `)]}'` prefix, cache hit avoids the HTTP call, pagination stops on a page without `_more_changes`, and a 503 followed by a 200 succeeds after one retry (mock `Session.get`). Put small fixture JSON files under tests/fixtures/.

Do not write collect.py yet. When done, show me how to run the tests and a one-line Python command that fetches the first 5 merged changes of openstack/nova from November 2026 using the client.