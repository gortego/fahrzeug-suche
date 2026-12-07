"""Tiny local ingest server.

The browser tab scrapes a portal and POSTs the parsed rows to this server,
which writes them to data/raw/. This keeps large payloads out of the
conversation and gives us plain JSON files to archive.

Start:  py fahrzeug/ingest_server.py [--port 8765] [--root .]
POST:   /ingest  {"name": "mobile-de-touran", "rows": [...]}
GET:    /health  -> {"ok": true}
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_BODY = 64 * 1024 * 1024  # 64 MiB, plenty for a few thousand listings
SAFE_NAME = re.compile(r"^[a-zA-Z0-9._-]{1,80}$")


class Handler(BaseHTTPRequestHandler):
    root: Path = Path(".")

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path.rstrip("/") == "/health":
            self._json(200, {"ok": True, "root": str(self.root)})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        route = self.path.rstrip("/")
        if route == "/snapshot":
            self._store_snapshot()
            return
        if route != "/ingest":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                raise ValueError(f"bad content length: {length}")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            name = str(payload.get("name") or "ingest")
            if not SAFE_NAME.match(name):
                raise ValueError("bad name")
            rows = payload.get("rows")
            if not isinstance(rows, list):
                raise ValueError("rows must be a list")

            out_dir = self.root / "data" / "raw"
            out_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            path = out_dir / f"{name}-{stamp}.json"
            doc = {
                "name": name,
                "received": datetime.now().isoformat(timespec="seconds"),
                "source": payload.get("source"),
                "query": payload.get("query"),
                "count": len(rows),
                "rows": rows,
            }
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"[ingest] {len(rows):5d} rows -> {path}")
            self._json(200, {"ok": True, "file": str(path), "count": len(rows)})
        except Exception as exc:  # noqa: BLE001 - report anything to the client
            print(f"[ingest] error: {exc}")
            self._json(400, {"ok": False, "error": str(exc)})

    def log_message(self, fmt: str, *args) -> None:  # quieter default logging
        if "/health" not in (args[0] if args else ""):
            print(f"[ingest] {fmt % args}")

    # ------------------------------------------------------------------ #

    def _store_snapshot(self) -> None:
        """POST /snapshot {"name": "...", "html": "<!doctype html>...", "url": "..."}

        Saves the page as snapshots/<YYYYMMDD>/<name>.html so the normal
        importer can pick it up later.
        """
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                raise ValueError(f"bad content length: {length}")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            name = str(payload.get("name") or "snapshot")
            if not SAFE_NAME.match(name):
                raise ValueError("bad name")
            html = payload.get("html")
            if not isinstance(html, str) or len(html) < 1000:
                raise ValueError("html missing or too short")

            out_dir = self.root / "snapshots" / datetime.now().strftime("%Y%m%d")
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{name}.html"
            path.write_text(html, encoding="utf-8")
            meta = out_dir / f"{name}.url.txt"
            meta.write_text(str(payload.get("url") or ""), encoding="utf-8")
            print(f"[snapshot] {len(html):>9,} chars -> {path}")
            self._json(200, {"ok": True, "file": str(path), "bytes": len(html)})
        except Exception as exc:  # noqa: BLE001
            print(f"[snapshot] error: {exc}")
            self._json(400, {"ok": False, "error": str(exc)})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    Handler.root = Path(args.root).resolve()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"[ingest] listening on http://127.0.0.1:{args.port} (root {Handler.root})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
