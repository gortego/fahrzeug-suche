"""Command line interface:  py -m fahrzeug <command>"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

from . import dashboard, snapshots, store

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data" / "listings.csv"
DEFAULT_SNAPSHOTS = ROOT / "snapshots"


def cmd_import(args: argparse.Namespace) -> int:
    root = Path(args.dir).resolve()
    data = Path(args.data)
    if not root.exists():
        print(f"Ordner nicht gefunden: {root}")
        return 2

    files = list(snapshots.iter_snapshot_files(root))
    if not files:
        print(f"Keine .mhtml/.html Dateien in {root}")
        return 2

    db = store.load(data)
    print(f"{len(files)} Datei(en) in {root}")
    for path in files:
        try:
            rows = snapshots.parse_file(path, root)
        except Exception as exc:  # noqa: BLE001 - keep going, report the file
            print(f"  ! {path.name}: {exc}")
            continue
        if not rows:
            print(f"  - {path.name}: keine Inserate erkannt")
            continue
        stats = store.upsert(db, rows)
        portals = sorted({r["portal"] for r in rows})
        print(f"  + {path.name}: {len(rows):4d} Inserate ({', '.join(portals)}) "
              f"-> {stats['neu']} neu, {stats['aktualisiert']} aktualisiert, {stats['unverändert']} unverändert")

    dupes = store.flag_duplicates(db)
    store.save(data, db)
    unique = sum(1 for r in db.values() if not r.get("dup_of"))
    print(f"\n{len(db)} Inserate in {data} ({unique} eindeutige Fahrzeuge, "
          f"{dupes['dubletten']} Dubletten über Portale hinweg)")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    data = Path(args.data)
    if not data.exists():
        print(f"Keine Daten: {data}\nErst 'py -m fahrzeug import' ausführen.")
        return 2
    rows = list(store.load(data).values())
    if not rows:
        print("Der Datensatz ist leer.")
        return 2
    defaults = {}
    cfg_path = ROOT / "config.json"
    if cfg_path.exists():
        defaults = json.loads(cfg_path.read_text(encoding="utf-8"))
    out = dashboard.build(
        rows, Path(args.out), Path(args.plotly), defaults, Path(args.locale),
        db_updated=datetime.fromtimestamp(data.stat().st_mtime),
    )
    size = out.stat().st_size / 1024 / 1024
    print(f"{len(rows)} Inserate -> {out} ({size:.1f} MB)")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    data = Path(args.data)
    if not data.exists():
        print(f"Keine Daten: {data}")
        return 2
    rows = list(store.load(data).values())
    if not rows:
        print("Der Datensatz ist leer.")
        return 2

    def med(values):
        vals = [v for v in values if v is not None]
        return statistics.median(vals) if vals else None

    def fmt(value, suffix=""):
        if value is None:
            return "–"
        if isinstance(value, float):
            value = round(value)
        return f"{value:,}".replace(",", ".") + suffix

    def fmt_year(value):
        return "–" if value is None else str(round(value))

    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row.get("model_group") or "unbekannt", []).append(row)

    print(f"{'Modell':22} {'n':>5} {'Median €':>10} {'Median km':>11} {'Baujahr':>9} {'Spanne €':>20}")
    print("-" * 82)
    for model, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        prices = [r["price_eur"] for r in items if r["price_eur"]]
        years = [r["ez_year"] for r in items if r["ez_year"]]
        span = f"{fmt(min(prices))} – {fmt(max(prices))}" if prices else "–"
        print(f"{model[:22]:22} {len(items):5d} {fmt(med(prices), ' €'):>10} "
              f"{fmt(med([r['km'] for r in items]), ' km'):>11} {fmt_year(med(years)):>9} {span:>20}")

    portals: dict[str, int] = {}
    for row in rows:
        portals[row.get("portal") or "?"] = portals.get(row.get("portal") or "?", 0) + 1
    unique = sum(1 for r in rows if not r.get("dup_of"))
    print("\nQuellen:", ", ".join(f"{k} {v}" for k, v in sorted(portals.items())))
    print(f"Fahrzeuge: {unique} eindeutig, {len(rows) - unique} Dubletten über Portale hinweg")
    dates = sorted({r["last_seen"] for r in rows if r.get("last_seen")})
    print("Stand:", dates[-1] if dates else "–")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    """Parse a single file and dump a few rows without touching the store."""
    path = Path(args.file)
    rows = snapshots.parse_file(path.resolve(), None)
    print(f"{path.name}: {len(rows)} Inserate")
    for row in rows[: args.limit]:
        print(f"  {row['model_group']:18} {str(row['ez_year'] or ''):>4}-{str(row['ez_month'] or ''):<2} "
              f"{str(row['km']):>7} km  {str(row['price_eur']):>9} €  {row['power_ps'] or '?':>3} PS  "
              f"{row['fuel'] or '?':<8} {row['seller_type'] or '?'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    try:  # Euro signs and umlauts in a legacy console
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    ap = argparse.ArgumentParser(prog="fahrzeug", description="Gebrauchtwagen-Statistik")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("import", help="gespeicherte Seiten einlesen und in die CSV übernehmen")
    p.add_argument("--dir", default=str(DEFAULT_SNAPSHOTS))
    p.add_argument("--data", default=str(DEFAULT_DATA))
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("build", help="HTML-Dashboard erzeugen")
    p.add_argument("--data", default=str(DEFAULT_DATA))
    p.add_argument("--out", default=str(ROOT / "dashboard.html"))
    p.add_argument("--plotly", default=str(ROOT / "assets" / "plotly.min.js"))
    p.add_argument("--locale", default=str(ROOT / "assets" / "plotly-locale-de.js"))
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("stats", help="Kennzahlen in der Konsole ausgeben")
    p.add_argument("--data", default=str(DEFAULT_DATA))
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("check", help="eine einzelne Datei parsen und Probezeilen zeigen")
    p.add_argument("file")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(func=cmd_check)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
