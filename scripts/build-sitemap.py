#!/usr/bin/env python3
"""Rebuild sitemap.xml from every directory that contains an index.html.

Usage: python3 scripts/build-sitemap.py [root-dir]
"""
import sys
from pathlib import Path

BASE = "https://arcmusic3.com"
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def main() -> None:
    urls = []
    for index in sorted(ROOT.rglob("index.html")):
        rel = index.parent.relative_to(ROOT)
        parts = rel.parts
        if any(p.startswith(".") for p in parts):
            continue
        path = "/".join(parts)
        urls.append(f"{BASE}/{path}/" if path else f"{BASE}/")
    urls.sort(key=lambda u: (u.count("/"), u))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        lines += ["  <url>", f"    <loc>{u}</loc>", "  </url>"]
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"sitemap.xml: {len(urls)} URLs")


if __name__ == "__main__":
    main()
