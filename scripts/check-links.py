#!/usr/bin/env python3
"""Check every external http(s) link used by the portal HTML files.

Usage: python3 scripts/check-links.py [root-dir] [report-path]

Exit code 1 when at least one link is "dead" (network error, timeout,
404, 410 or 5xx). 401/403 and other 4xx are listed as warnings only,
because many SNS sites refuse automated requests while the page itself
is fine.
"""
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
REPORT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("link-check-report.md")
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
ATTR = re.compile(r"""(?:href|src)\s*=\s*["'](https?://[^"'#\s]+)["']""", re.I)


def collect(root: Path) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for html in sorted(root.rglob("*.html")):
        if ".git" in html.parts or ".github" in html.parts:
            continue
        text = html.read_text(encoding="utf-8", errors="ignore")
        for url in ATTR.findall(text):
            found.setdefault(url, set()).add(str(html.relative_to(root)))
    return found


def check(url: str) -> tuple[str, str]:
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as res:
                return ("dead", f"HTTP {res.status}") if res.status >= 500 else ("ok", f"HTTP {res.status}")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return ("dead", f"HTTP {e.code}")
            if e.code >= 500:
                return ("dead", f"HTTP {e.code}")
            if e.code in (405, 501) and method == "HEAD":
                continue
            return ("warn", f"HTTP {e.code}")
        except Exception as e:  # DNS, connect, timeout, SSL...
            if method == "HEAD":
                continue
            return ("dead", f"{type(e).__name__}: {e}")
    return ("dead", "no response")


def main() -> int:
    links = collect(ROOT)
    dead, warn, ok = [], [], 0
    for url in sorted(links):
        kind, detail = check(url)
        pages = ", ".join(sorted(links[url]))
        if kind == "dead":
            dead.append((url, detail, pages))
        elif kind == "warn":
            warn.append((url, detail, pages))
        else:
            ok += 1
    lines = [f"Checked {len(links)} unique external links: {ok} OK, "
             f"{len(dead)} dead, {len(warn)} warnings.", ""]
    if dead:
        lines.append("## Dead links")
        lines += [f"- {url} ({detail}) — used in: {pages}" for url, detail, pages in dead]
        lines.append("")
    if warn:
        lines.append("## Warnings (site refused the automated check; verify by hand)")
        lines += [f"- {url} ({detail}) — used in: {pages}" for url, detail, pages in warn]
        lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 1 if dead else 0


if __name__ == "__main__":
    sys.exit(main())
