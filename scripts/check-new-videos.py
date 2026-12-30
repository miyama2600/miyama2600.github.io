#!/usr/bin/env python3
"""Compare the channel's YouTube RSS feed against the per-song pages.

Writes new-videos-report.md and exits 1 when the feed contains videos
that have no song page yet. Titles containing #Shorts are skipped
(the feed mixes Shorts with full MVs; full-MV titles never carry it).
"""
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCJlBSnhdlzWDCBFMqVZx7jA"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
REPORT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("new-videos-report.md")
NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def page_video_ids(root: Path) -> set[str]:
    ids = set()
    songs = root / "songs"
    if songs.is_dir():
        for page in songs.rglob("index.html"):
            ids |= set(re.findall(r"(?:embed/|watch\?v=)([A-Za-z0-9_-]{11})",
                                  page.read_text(encoding="utf-8", errors="ignore")))
    return ids


def main() -> int:
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"})
    tree = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                tree = ET.parse(res)
            break
        except Exception:
            if attempt == 2:
                raise
            import time
            time.sleep(10 * (attempt + 1))
    known = page_video_ids(ROOT)
    new = []
    for entry in tree.getroot().findall("atom:entry", NS):
        vid = entry.findtext("yt:videoId", namespaces=NS) or ""
        title = entry.findtext("atom:title", namespaces=NS) or ""
        published = (entry.findtext("atom:published", namespaces=NS) or "")[:10]
        if not vid or vid in known or "#shorts" in title.lower():
            continue
        new.append((vid, title, published))
    lines = []
    if new:
        lines.append("Videos on the channel that have no song page yet:")
        lines += [f"- [{title}](https://www.youtube.com/watch?v={vid}) (published {date})"
                  for vid, title, date in new]
        lines.append("")
        lines.append("Next step: create songs/<slug>/index.html for each and rebuild the sitemap.")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) if lines else "No new videos without a song page.")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
