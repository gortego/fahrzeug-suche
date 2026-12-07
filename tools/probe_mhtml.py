"""Probe an .mhtml snapshot: list parts and look for embedded listing JSON."""

from __future__ import annotations

import email
import json
import re
import sys
from pathlib import Path


def load_parts(path: Path):
    msg = email.message_from_bytes(path.read_bytes())
    for i, part in enumerate(msg.walk()):
        ctype = part.get_content_type()
        payload = part.get_payload(decode=True) or b""
        yield i, ctype, part.get("Content-Location"), len(payload), payload


def main() -> None:
    for arg in sys.argv[1:]:
        p = Path(arg)
        print(f"\n=== {p.name} ({p.stat().st_size:,} bytes)")
        for i, ctype, loc, size, payload in load_parts(p):
            if ctype == "text/html" and size > 10_000:
                html = payload.decode("utf-8", "replace")
                print(f"  [{i}] {ctype} {size:,} loc={loc}")
                nexts = re.findall(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
                print(f"      __NEXT_DATA__ blocks: {len(nexts)}")
                for block in nexts:
                    data = json.loads(block)
                    pp = data.get("props", {}).get("pageProps", {})
                    print("      pageProps keys:", list(pp)[:20])
                    for key, val in pp.items():
                        if isinstance(val, list) and val and isinstance(val[0], dict):
                            print(f"      list '{key}': {len(val)} items, sample keys: {list(val[0])[:25]}")
                        elif isinstance(val, dict):
                            print(f"      dict '{key}': keys {list(val)[:15]}")
                # sanity: does the visible HTML contain prices?
                print("      '€' count:", html.count("&euro;") + html.count("€"), " 'km' count:", html.count(" km"))


if __name__ == "__main__":
    main()
