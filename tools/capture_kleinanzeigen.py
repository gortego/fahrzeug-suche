"""Capture Kleinanzeigen result pages for the tracked models.

Kleinanzeigen only applies the mileage / first-registration filters when the
search form is submitted with duplicated ``attributeMap[...]`` fields.  The
canonical result of that POST is a GET URL of the form

    /s-autos/<plz>/preis::25000/sortierung:preis/<keyword>/k0c216l<loc>r<radius>
        +autos.ez_i:2019%2C+autos.km_i:%2C125000

``sortierung:preis`` is important: the default sorting only server-renders a
subset of the result list, while price sorting renders every card on the page.

Usage:
    py tools/capture_kleinanzeigen.py                 # -> snapshots/YYYYMMDD
    py tools/capture_kleinanzeigen.py --dir snapshots/20261209
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "de-DE,de;q=0.9",
}

HOST = "https://www.kleinanzeigen.de"
# 40878 Ratingen -> location id 1776, radius 150 km, cars category 216.
PREFIX = "/s-autos/40878/preis::25000/"
ATTR = "+autos.ez_i:2019%2C+autos.km_i:%2C125000"

MODELS = [
    ("volkswagen-touran", "touran"),
    ("volkswagen-sharan", "sharan"),
    ("seat-alhambra", "alhambra"),
]

ROOT = Path(__file__).resolve().parent.parent


def build_url(slug: str, page: int) -> str:
    page_part = "" if page <= 1 else f"seite:{page}/"
    return HOST + PREFIX + page_part + f"sortierung:preis/{slug}/k0c216l1776r150" + ATTR


def fetch(url: str, retries: int = 3) -> tuple[str, str]:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                html = resp.read().decode("utf-8", "ignore")
                return html, resp.geturl()
        except Exception as exc:  # noqa: BLE001 - retry transient failures
            last = exc
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"fetch failed: {url}: {last}")


def result_total(html: str) -> int | None:
    m = re.search(r"1\s*-\s*\d+\s+von\s+([\d.]+)\s+Ergebnissen", html)
    return int(m.group(1).replace(".", "")) if m else None


def card_count(html: str) -> int:
    start = html.find('<ul id="srchrslt-adtable"')
    if start < 0:
        return 0
    end = html.find("</ul>", start)
    return html.count("<article", start, end)


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    ap = argparse.ArgumentParser(description="Kleinanzeigen-Seiten sichern")
    ap.add_argument("--dir", default=str(ROOT / "snapshots" / date.today().strftime("%Y%m%d")))
    ap.add_argument("--pause", type=float, default=1.5, help="Sekunden zwischen Abrufen")
    args = ap.parse_args(argv)

    out = Path(args.dir)
    out.mkdir(parents=True, exist_ok=True)

    for slug, short in MODELS:
        first_url = build_url(slug, 1)
        html, final = fetch(first_url)
        total = result_total(html)
        pages = max(1, math.ceil((total or 0) / 25))
        print(f"{slug}: {total} Ergebnisse -> {pages} Seite(n)")
        for page in range(1, pages + 1):
            url = build_url(slug, page)
            html, final = fetch(url)
            name = f"ka-{short}-p{page:02d}"
            (out / f"{name}.html").write_text(html, encoding="utf-8")
            (out / f"{name}.url.txt").write_text(final + "\n", encoding="utf-8")
            print(f"  + {name}.html ({card_count(html)} Karten, {len(html) / 1024:.0f} kB)")
            if page < pages:
                time.sleep(args.pause)
        time.sleep(args.pause)
    print(f"\nGespeichert in {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
