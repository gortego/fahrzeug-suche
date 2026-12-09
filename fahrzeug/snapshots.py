"""Extract listings from saved pages (.mhtml / .html) of car portals.

Currently supported:
  * AutoScout24  list pages (server rendered, rich data-* attributes)
  * mobile.de    list pages (server rendered, data-testid based)

Everything is stdlib only: MHTML is parsed with :mod:`email`, the cards with
small regex passes over the article markup.
"""

from __future__ import annotations

import email
import re
from datetime import date
from pathlib import Path
from typing import Iterable

from . import normalize as nz

# --------------------------------------------------------------------------- #
# MHTML


def mhtml_parts(path: Path) -> tuple[str, str | None]:
    """Return (html, content_location) of the main HTML part of an .mhtml file."""
    msg = email.message_from_bytes(path.read_bytes())
    best: tuple[int, str, str | None] | None = None
    for part in msg.walk():
        if part.get_content_type() != "text/html":
            continue
        payload = part.get_payload(decode=True) or b""
        if best is None or len(payload) > best[0]:
            html = payload.decode("utf-8", "replace")
            best = (len(payload), html, part.get("Content-Location"))
    if best is None:
        raise ValueError(f"no HTML part in {path}")
    return best[1], best[2]


def load_html(path: Path) -> tuple[str, str | None]:
    suffix = path.suffix.lower()
    if suffix in {".mhtml", ".mht"}:
        return mhtml_parts(path)
    if suffix in {".html", ".htm"}:
        return path.read_text(encoding="utf-8", errors="replace"), None
    raise ValueError(f"unsupported file type: {path}")


def detect_portal(html: str, location: str | None = None, name: str = "") -> str:
    hay = " ".join(filter(None, [location, name, html[:100_000]]))
    if "autoscout24" in hay:
        return "AutoScout24"
    if "mobile.de" in hay:
        return "mobile.de"
    if "kleinanzeigen" in hay:
        return "Kleinanzeigen"
    return "unbekannt"


# --------------------------------------------------------------------------- #
# generic helpers

_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
_FUEL_CODES = {
    "b": "Benzin",
    "d": "Diesel",
    "e": "Elektro",
    "h": "Hybrid",
    "m": "Mild-Hybrid",
    "l": "LPG",
    "c": "CNG",
    "g": "Gas",
}
_PRICE_LABELS = {
    "top-price": "Guter Preis",
    "good-price": "Guter Preis",
    "fair-price": "Fairer Preis",
    "somewhat-expensive": "Erhöhter Preis",
    "expensive": "Erhöhter Preis",
    "toolow-price": "Guter Preis",
}


def _attrs(tag: str) -> dict[str, str]:
    return {k.lower(): v for k, v in _ATTR.findall(tag)}


def _strip_tags(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html)
    text = text.replace("&nbsp;", " ").replace("&euro;", "€").replace("&amp;", "&")
    text = text.replace("&middot;", "·").replace("&#8364;", "€")
    return nz.clean(text)


def _month_year(value: str | None) -> tuple[int | None, int | None]:
    if not value:
        return None, None
    return nz.parse_first_registration(value.replace("-", "/"))


def _row(**kw) -> dict:
    base = {
        "portal": "",
        "external_id": "",
        "url": "",
        "make": "",
        "model": "",
        "title": "",
        "subtitle": "",
        "price_eur": None,
        "km": None,
        "ez_year": None,
        "ez_month": None,
        "power_kw": None,
        "power_ps": None,
        "seats": None,
        "fuel": None,
        "gearbox": None,
        "seller": None,
        "seller_type": None,
        "zip": None,
        "city": None,
        "price_label": None,
        "condition": None,
        "origin": None,
        "source_file": "",
        "first_seen": date.today().isoformat(),
        "last_seen": date.today().isoformat(),
    }
    base.update(kw)
    return base


# --------------------------------------------------------------------------- #
# AutoScout24


def parse_as24(html: str, source_file: str = "") -> list[dict]:
    rows: list[dict] = []
    for m in re.finditer(r"<article\b([^>]*)>(.*?)</article>", html, re.S):
        body = m.group(2)
        tag = "<article" + m.group(1) + ">"
        a = _attrs(tag)
        if a.get("data-testid") not in {"list-item", "list-item-ada"} and "data-guid" not in a:
            continue
        # canonical listing link (strip tracking query)
        link = ""
        lm = re.search(r'href="(https://www\.autoscout24\.de/angebote/[^"?]+)', body)
        if lm:
            link = lm.group(1)
        ext_id = a.get("data-guid") or (link.rsplit("-", 1)[-1] if link else "")
        # Snapshots often lack the listing href (it is rendered client-side),
        # but AutoScout24 resolves /angebote/<guid> to the canonical detail page.
        if not link and a.get("data-guid"):
            link = f"https://www.autoscout24.de/angebote/{a['data-guid']}"

        title = _first(r'ListItemTitle_title__[\w]+\s*"[^>]*>(.*?)</span>', body)
        subtitle = _first(r'ListItemTitle_subtitle__[\w]+\s*"[^>]*>(.*?)</span>', body)
        pills = [
            _strip_tags(p) for p in re.findall(r'class="ListItemPill_text__[\w]+"[^>]*>(.*?)</span>', body, re.S)
        ]
        pill_text = " | ".join(pills)
        seller = _first(r'data-testid="dealer-company-name"[^>]*>(.*?)</span>', body)
        address = _first(r'data-testid="dealer-address"[^>]*>(.*?)</span>', body)
        zip_code, city = nz.parse_location(address)

        ez_year, ez_month = _month_year(a.get("data-first-registration"))
        kw, ps = nz.parse_power(pill_text)
        fuel = _FUEL_CODES.get(a.get("data-fuel-type", ""), None) or nz.parse_fuel(pill_text)
        label = _PRICE_LABELS.get((a.get("data-price-label") or "").strip())
        seller_type = {"d": "Händler", "p": "Privat"}.get(a.get("data-seller-type", ""))

        price = nz.parse_price(a.get("data-price")) if a.get("data-price") else None
        if price is None:
            price = nz.parse_price(pill_text)

        rows.append(
            _row(
                portal="AutoScout24",
                external_id=ext_id,
                url=link,
                make=a.get("data-make", ""),
                model=a.get("data-model", ""),
                title=_strip_tags(title) if title else "",
                subtitle=_strip_tags(subtitle) if subtitle else "",
                price_eur=price,
                km=nz.parse_km(a.get("data-mileage")) if a.get("data-mileage") else nz.parse_km(pill_text),
                ez_year=ez_year,
                ez_month=ez_month,
                power_kw=kw,
                power_ps=ps,
                fuel=fuel,
                gearbox=nz.parse_gearbox(pill_text),
                seller=_strip_tags(seller) if seller else None,
                seller_type=seller_type or None,
                zip=zip_code,
                city=city,
                price_label=label,
                condition=nz.parse_condition(pill_text),
                source_file=source_file,
            )
        )
    return rows


# --------------------------------------------------------------------------- #
# mobile.de


def parse_mobile(html: str, source_file: str = "") -> list[dict]:
    rows: list[dict] = []
    for m in re.finditer(r"<article\b[^>]*listingContentBox[^>]*>(.*?)</article>", html, re.S):
        body = m.group(1)
        # Promoted "eyeCatcher" ads ignore the radius filter and are often far
        # outside the searched area, so they are not part of the result list.
        if "eyeCatcher" in body:
            continue
        link = _first(r'href="(https://suchen\.mobile\.de/fahrzeuge/details\.html\?id=\d+)', body)
        ext_id = _first(r"\?id=(\d+)", link) if link else ""
        title = _first(r'class="[^"]*titleCardView[^"]*"[^>]*>(.*?)</span>', body)
        subtitle = _first(r'class="[^"]*subTitle[^"]*"[^>]*>(.*?)</span>', body)
        price_txt = _first(r'data-testid="price-label"[^>]*>(.*?)</span>', body)
        attributes = _first(r'data-testid="listing-details-attributes"[^>]*>(.*?)</div>', body)
        attributes = _strip_tags(attributes) if attributes else ""
        seller = _first(r'[_a-zA-Z0-9]+_dealerName"[^>]*>(.*?)</span>', body)
        address = _first(r'[_a-zA-Z0-9]+_dealerLocation"[^>]*>(.*?)</span>', body)
        zip_code, city = nz.parse_location(_strip_tags(address) if address else None)
        seller_type = "Privat" if "Privatanbieter" in body else "Händler"

        ez_year, ez_month = nz.parse_first_registration(attributes)
        kw, ps = nz.parse_power(attributes)
        rows.append(
            _row(
                portal="mobile.de",
                external_id=ext_id,
                url=link,
                make="",
                model="",
                title=_strip_tags(title) if title else "",
                subtitle=_strip_tags(subtitle) if subtitle else "",
                price_eur=nz.parse_price(_strip_tags(price_txt)) if price_txt else None,
                km=nz.parse_km(attributes),
                ez_year=ez_year,
                ez_month=ez_month,
                power_kw=kw,
                power_ps=ps,
                fuel=nz.parse_fuel(attributes),
                gearbox=nz.parse_gearbox(attributes),
                seller=_strip_tags(seller) if seller else None,
                seller_type=seller_type,
                zip=zip_code,
                city=city,
                price_label=next(
                    (t for t in ("Guter Preis", "Fairer Preis", "Erhöhter Preis") if t in _strip_tags(body)),
                    None,
                ),
                condition=nz.parse_condition(attributes) or nz.parse_condition(_strip_tags(body)),
                source_file=source_file,
            )
        )
    return rows


# --------------------------------------------------------------------------- #
# dispatch


def detect_origin(path: Path) -> str:
    """'manuell' for pages the user saved, 'auto' for pages captured by the ingest server.

    The ingest server writes a ``<name>.url.txt`` next to every HTML capture,
    so an HTML file with that sibling is an automated capture.
    """
    if path.suffix.lower() in {".html", ".htm"} and path.with_suffix(".url.txt").exists():
        return "auto"
    return "manuell"


def parse_file(path: Path, root: Path | None = None) -> list[dict]:
    html, location = load_html(path)
    portal = detect_portal(html, location, path.name)
    rel = str(path.relative_to(root)) if root and path.is_relative_to(root) else str(path)
    origin = detect_origin(path)
    if portal == "AutoScout24":
        rows = parse_as24(html, rel)
    elif portal == "mobile.de":
        rows = parse_mobile(html, rel)
    else:
        rows = []

    for row in rows:
        canon = nz.detect_model(" ".join(filter(None, [row["make"], row["model"], row["title"], row["subtitle"]])))
        row["model_group"] = canon or nz.clean(row["title"]) or "unbekannt"
        row["seats"] = nz.parse_seats(row.get("title"), row.get("subtitle"))
        row["query"] = location or ""
        row["origin"] = origin
    return rows


def iter_snapshot_files(root: Path) -> Iterable[Path]:
    for ext in ("*.mhtml", "*.mht", "*.html", "*.htm"):
        yield from sorted(root.rglob(ext))


def _first(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else None
