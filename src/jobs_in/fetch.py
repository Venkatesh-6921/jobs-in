"""One HTTP client for every source.

Rules that keep a free tool from being blocked, or from hammering a government
site: a single connection pool, an honest User-Agent, a delay per host, bounded
retries, and a hard cap on how much HTML gets read.

On the User-Agent: sending `jobs-in/0.1` gets blocked outright by at least one
of these sites, which answers a real browser with 200. The compromise is a
descriptive suffix on a browser string — the site cannot tell us apart from a
visitor, but an operator reading their own logs can.

Because that is a compromise, robots.txt is checked per host before fetching
anything, and a disallowed path is skipped. Being polite is not a preference
here; it is what keeps the project running.
"""

from __future__ import annotations

import re
import threading
import time
from urllib.parse import urljoin, urlparse

import httpx

# A browser string with an honest suffix.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 "
    "(+jobs-in open dataset; contact via GitHub)"
)

DEFAULT_TIMEOUT = 20.0
DEFAULT_RETRIES = 2
DEFAULT_DELAY = 1.0
MAX_BYTES = 4_000_000

# robots.txt is cached per host for the life of the fetcher.
_ROBOTS_TTL = 3600.0


def _parse_robots(text: str) -> list[tuple[str, bool]]:
    """Return (path_prefix, allowed) rules from robots.txt.

    Only the `User-agent: *` and our own group are read. Full RFC 9309 handling
    is out of scope; this is deliberately simple and conservative.
    """
    rules: list[tuple[str, bool]] = []
    active = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field = field.strip().lower()
        value = value.strip()

        if field == "user-agent":
            active = value == "*" or "jobs-in" in value.lower()
        elif active and field in ("allow", "disallow") and value:
            rules.append((value, field == "allow"))
    return rules


def _robots_allows(rules: list[tuple[str, bool]], path: str) -> bool:
    """Longest matching rule wins, the usual convention.

    robots.txt patterns are prefix matches where `*` means "any sequence", so
    `/*?utm_` means "a path that contains ?utm_". Treating a rule as a plain
    string prefix silently lets tracking URLs through, which is exactly the kind
    of thing that gets a crawler blocked.
    """
    best_len = -1
    allowed = True

    for pattern, is_allow in rules:
        regex = "^" + re.escape(pattern).replace(r"\*", ".*")
        if re.match(regex, path) and len(pattern) > best_len:
            best_len = len(pattern)
            allowed = is_allow

    return allowed


class Fetcher:
    """Thread-safe fetch helper with per-host politeness."""

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        delay: float = DEFAULT_DELAY,
        respect_robots: bool = True,
    ) -> None:
        self.timeout = timeout
        self.retries = retries
        self.delay = delay
        self.respect_robots = respect_robots
        self._lock = threading.Lock()
        self._last_hit: dict[str, float] = {}
        self._robots: dict[str, tuple[float, list[tuple[str, bool]]]] = {}
        # Why the last request produced nothing. A run report that says "no
        # response" cannot be acted on; "HTTP 403" can.
        self.last_status: int | None = None
        self.last_error: str = ""
        self._client = httpx.Client(
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-IN,en;q=0.9",
            },
            timeout=timeout,
            follow_redirects=True,
        )

    # -- lifecycle ---------------------------------------------------------

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "Fetcher":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- internals ---------------------------------------------------------

    def _wait_for_host(self, host: str) -> None:
        with self._lock:
            last = self._last_hit.get(host, 0.0)
            now = time.monotonic()
            wait = self.delay - (now - last)
            if wait > 0:
                time.sleep(wait)
            self._last_hit[host] = time.monotonic()

    def _robots_for(self, scheme: str, host: str) -> list[tuple[str, bool]]:
        """Fetch and cache robots.txt for a host."""
        key = f"{scheme}://{host}"
        now = time.monotonic()
        cached = self._robots.get(key)
        if cached and (now - cached[0]) < _ROBOTS_TTL:
            return cached[1]

        rules: list[tuple[str, bool]] = []
        try:
            response = self._client.get(urljoin(key, "/robots.txt"))
            if response.status_code == 200:
                rules = _parse_robots(response.text)
        except (httpx.HTTPError, OSError):
            # No robots.txt, or unreachable: treat as allowed. This is the
            # documented behaviour for a missing file.
            rules = []

        self._robots[key] = (now, rules)
        return rules

    # -- public ------------------------------------------------------------

    def get(self, url: str, *, headers: dict | None = None) -> httpx.Response | None:
        """GET with retries. Returns None when every attempt failed."""
        if not url or not url.startswith(("http://", "https://")):
            self.last_status, self.last_error = None, "bad url"
            return None

        parsed = urlparse(url)
        host = parsed.netloc

        if self.respect_robots:
            rules = self._robots_for(parsed.scheme, host)
            if rules and not _robots_allows(rules, parsed.path or "/"):
                self.last_status, self.last_error = None, "blocked by robots.txt"
                return None

        self.last_status, self.last_error = None, "no attempt"
        for attempt in range(self.retries + 1):
            self._wait_for_host(host)
            try:
                response = self._client.get(url, headers=headers)
            except (httpx.HTTPError, OSError) as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"[:160]
                time.sleep(0.8 * (attempt + 1))
                continue

            self.last_status = response.status_code

            # Back off on the codes that mean "slow down", not "wrong request".
            if response.status_code in (429, 500, 502, 503, 504):
                self.last_error = f"HTTP {response.status_code}"
                time.sleep(1.0 * (attempt + 1))
                continue

            if response.status_code >= 400:
                self.last_error = f"HTTP {response.status_code}"
                return None

            self.last_error = ""
            return response

        return None

    def text(self, url: str, *, headers: dict | None = None) -> str:
        """GET and decode, capped in size."""
        response = self.get(url, headers=headers)
        if response is None:
            return ""
        content = response.content[:MAX_BYTES]
        encoding = response.encoding or "utf-8"
        body = content.decode(encoding, errors="replace")
        if not body.strip():
            self.last_error = f"HTTP {response.status_code}, empty body"
        return body

