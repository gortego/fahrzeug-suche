"""CSV backed listing store with upsert semantics."""

from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path

FIELDS = [
    "portal",
    "external_id",
    "url",
    "model_group",
    "make",
    "model",
    "title",
    "subtitle",
    "price_eur",
    "km",
    "ez_year",
    "ez_month",
    "power_kw",
    "power_ps",
    "seats",
    "fuel",
    "gearbox",
    "seller",
    "seller_type",
    "zip",
    "city",
    "price_label",
    "condition",
    "origin",
    "origins",
    "query",
    "source_file",
    "first_seen",
    "last_seen",
    "dup_of",
    "dup_portals",
]

NUMERIC = {"price_eur": float, "km": int, "ez_year": int, "ez_month": int,
           "power_kw": int, "power_ps": int, "seats": int}

# A car on two portals almost always has the exact same mileage and a very
# similar price. The relaxed window only applies when seller or ZIP match,
# which catches the same dealer updating the price on just one portal.
DUPLICATE_KM_TOL = 100
DUPLICATE_PRICE_TOL = 0.01
DUPLICATE_PRICE_MIN = 200.0

DUPLICATE_KM_TOL_LOOSE = 500
DUPLICATE_PRICE_TOL_LOOSE = 0.02
DUPLICATE_PRICE_MIN_LOOSE = 500.0

# Which listing survives when the same car is posted on several portals.
PORTAL_PRIORITY = {"AutoScout24": 0, "mobile.de": 1, "Kleinanzeigen": 2}


def _key(row: dict) -> str:
    if row.get("portal") and row.get("external_id"):
        return f"{row['portal']}|{row['external_id']}"
    return f"{row.get('portal')}|{row.get('url')}|{row.get('price_eur')}|{row.get('km')}"


def load(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows: dict[str, dict] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for raw in csv.DictReader(fh):
            row = {k: (raw.get(k) or "").strip() or None for k in FIELDS}
            for field, cast in NUMERIC.items():
                if row.get(field) is not None:
                    try:
                        row[field] = cast(float(row[field]))  # type: ignore[arg-type]
                    except (TypeError, ValueError):
                        row[field] = None
            rows[_key(row)] = row
    return rows


def save(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for key in sorted(rows, key=lambda k: (rows[k].get("model_group") or "", -(rows[k].get("price_eur") or 0))):
            writer.writerow({k: ("" if rows[key].get(k) is None else rows[key].get(k)) for k in FIELDS})
    tmp.replace(path)


def _merge_origins(*values: str | None) -> str | None:
    found: set[str] = set()
    for value in values:
        found.update(part for part in (value or "").split(",") if part)
    return ",".join(sorted(found)) or None


def upsert(store: dict[str, dict], rows: list[dict]) -> dict:
    today = date.today().isoformat()
    stats = {"neu": 0, "aktualisiert": 0, "unverändert": 0}
    for row in rows:
        key = _key(row)
        old = store.get(key)
        clean = {k: row.get(k) for k in FIELDS}
        clean["first_seen"] = (old or {}).get("first_seen") or today
        clean["last_seen"] = today
        clean["origins"] = _merge_origins(
            (old or {}).get("origins"), (old or {}).get("origin"), row.get("origin")
        )
        if old is None:
            store[key] = clean
            stats["neu"] += 1
        else:
            changed = any(old.get(k) != clean.get(k) for k in FIELDS if k not in {"first_seen", "last_seen"})
            store[key] = clean
            stats["aktualisiert" if changed else "unverändert"] += 1
    return stats


_LEGAL_FORMS = re.compile(r"\b(gmbh|mbh|co|kg|ohg|ag|ug|ek|gbr|inc|ltd|sarl|srl)\b", re.I)


def _seller_key(name: str | None) -> str:
    """Normalise a dealer name so 'Muster GmbH' == 'Muster oHG'."""
    s = (name or "").lower()
    s = s.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = _LEGAL_FORMS.sub(" ", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def _same_seller(a: dict, b: dict) -> bool:
    ka, kb = _seller_key(a.get("seller")), _seller_key(b.get("seller"))
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    short = min(ka, kb, key=len)
    return len(short) >= 8 and (ka.startswith(kb) or kb.startswith(ka))


def _same_vehicle(a: dict, b: dict) -> bool:
    pa, pb = a.get("price_eur"), b.get("price_eur")
    ka, kb = a.get("km"), b.get("km")
    if not pa or not pb or ka is None or kb is None:
        return False
    if a.get("model_group") != b.get("model_group"):
        return False
    if a.get("ez_year") != b.get("ez_year"):
        return False
    if a.get("power_ps") and b.get("power_ps") and a["power_ps"] != b["power_ps"]:
        return False
    if a.get("ez_month") and b.get("ez_month") and a["ez_month"] != b["ez_month"]:
        return False

    km_diff = abs(ka - kb)
    price_diff = abs(pa - pb)
    top_price = max(pa, pb)

    if km_diff <= DUPLICATE_KM_TOL and price_diff <= max(DUPLICATE_PRICE_MIN, DUPLICATE_PRICE_TOL * top_price):
        return True

    same_place = bool(a.get("zip") and b.get("zip") and a["zip"] == b["zip"])
    if not (same_place or _same_seller(a, b)):
        return False
    return (
        km_diff <= DUPLICATE_KM_TOL_LOOSE
        and price_diff <= max(DUPLICATE_PRICE_MIN_LOOSE, DUPLICATE_PRICE_TOL_LOOSE * top_price)
    )


def flag_duplicates(db: dict[str, dict]) -> dict:
    """Mark listings that look like the same car on another portal.

    The row that survives (``dup_of`` stays empty) is chosen by portal priority
    so the table shows each physical car once by default.
    """
    for row in db.values():
        row["dup_of"] = None
        row["dup_portals"] = None

    buckets: dict[tuple, list[str]] = {}
    for key, row in db.items():
        if not row.get("model_group") or row["model_group"] == "unbekannt":
            continue
        if not row.get("price_eur") or row.get("km") is None:
            continue
        buckets.setdefault((row["model_group"], row.get("ez_year")), []).append(key)

    dup_count = 0
    for keys in buckets.values():
        if len(keys) < 2:
            continue
        ordered = sorted(
            keys,
            key=lambda k: (
                PORTAL_PRIORITY.get(db[k].get("portal") or "", 9),
                db[k].get("first_seen") or "",
                db[k].get("price_eur") or 0,
            ),
        )
        kept: list[str] = []
        for key in ordered:
            row = db[key]
            twin = next((k for k in kept if _same_vehicle(db[k], row)), None)
            if twin is None:
                kept.append(key)
                continue
            row["dup_of"] = twin
            dup_count += 1
            portals = {db[twin].get("portal") or "?", row.get("portal") or "?"}
            for k in (twin, key):
                merged = set(filter(None, (db[k].get("dup_portals") or "").split(","))) | portals
                db[k]["dup_portals"] = ",".join(sorted(merged))

    return {"dubletten": dup_count, "eindeutig": len(db) - dup_count}
