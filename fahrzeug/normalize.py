"""Normalisation helpers for German car listings (stdlib only)."""

from __future__ import annotations

import re
import unicodedata

NBSP = "\u00a0\u202f\u2009"

FUELS = {
    "benzin": "Benzin",
    "diesel": "Diesel",
    "elektro": "Elektro",
    "strom": "Elektro",
    "hybrid": "Hybrid",
    "plug-in-hybrid": "Plug-in-Hybrid",
    "plugin-hybrid": "Plug-in-Hybrid",
    "mild-hybrid": "Mild-Hybrid",
    "gas": "Gas",
    "lpg": "LPG",
    "cng": "CNG",
    "ethanol": "Ethanol",
    "wasserstoff": "Wasserstoff",
}

GEARBOXES = {
    "schaltgetriebe": "Schaltgetriebe",
    "manuell": "Schaltgetriebe",
    "automatik": "Automatik",
    "automatikgetriebe": "Automatik",
    "halbautomatik": "Halbautomatik",
    "doppelkupplung": "Automatik",
    "dsg": "Automatik",
}

# model -> canonical label; keys are lowercase substrings searched in the title
MODEL_ALIASES = {
    "touran": "VW Touran",
    "sharan": "VW Sharan",
    "alhambra": "Seat Alhambra",
}


def clean(text: str | None) -> str:
    if not text:
        return ""
    text = text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_price(text: str | None) -> float | None:
    """'21.220 €' -> 21220.0 ; 'Preis auf Anfrage' -> None."""
    s = clean(text).lower()
    if not s:
        return None
    if any(k in s for k in ("anfrage", "auf anfrage", "keine angabe")):
        return None
    # drop currency and per-month markers, keep digits and separators
    s = s.replace("€", " ").replace("eur", " ")
    s = re.sub(r"(mtl\.?|monatlich|inkl\.?.*)$", " ", s)
    m = re.search(r"\d[\d.,]*", s)
    if not m:
        return None
    raw = m.group(0)
    # German format: dots are thousands separators
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        return float(raw.replace(".", ""))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+,\d{1,2}", raw):
        return float(raw.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d+", raw):
        return float(raw)
    if re.fullmatch(r"\d+,\d{1,2}", raw):
        return float(raw.replace(",", "."))
    # anything else (e.g. '1.2345') is not a price we trust
    return None


def parse_km(text: str | None) -> int | None:
    """'72.284 km' -> 72284 ; 'EZ 09/2019 • 72.284 km' -> 72284."""
    s = clean(text)
    m = re.search(r"([\d.]{1,12})\s*km\b", s, re.I)
    if m:
        raw = m.group(1)
    elif re.fullmatch(r"[\d.]{1,12}", s):
        raw = s
    else:
        return None
    raw = raw.rstrip(".,").replace(".", "").replace(",", "")
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if 0 <= value <= 1_000_000 else None


def parse_first_registration(text: str | None) -> tuple[int | None, int | None]:
    """'EZ 09/2019' -> (2019, 9) ; '03/2019' -> (2019, 3) ; '2019' -> (2019, None)."""
    s = clean(text)
    m = re.search(r"(\d{1,2})/(\d{4})", s)
    if m:
        month, year = int(m.group(1)), int(m.group(2))
        if 1 <= month <= 12 and 1950 <= year <= 2100:
            return year, month
    m = re.search(r"(19|20)\d{2}", s)
    if m:
        year = int(m.group(0))
        # reject years that look like a price or mileage inside a long number
        return year, None
    return None, None


def parse_power(text: str | None) -> tuple[int | None, int | None]:
    """'110 kW (150 PS)' -> (110, 150)."""
    s = clean(text)
    kw = re.search(r"(\d{1,4})\s*kW", s, re.I)
    ps = re.search(r"(\d{1,4})\s*PS", s, re.I)
    return (
        int(kw.group(1)) if kw else None,
        int(ps.group(1)) if ps else None,
    )


SEATS_RE = re.compile(
    r"(?<!\d)([5-9])\s*[-.\s]?\s*(?:Sitz(?:er|e|plätze)?|Si\.)",
    re.I,
)


def parse_seats(*texts: str | None) -> int | None:
    """'7-Sitzer' / '7 Sitze' / '7-Si.' -> 7 ; no mention -> None."""
    for text in texts:
        s = clean(text)
        if not s:
            continue
        m = SEATS_RE.search(s)
        if m:
            value = int(m.group(1))
            if 5 <= value <= 9:
                return value
    return None


def parse_fuel(text: str | None) -> str | None:
    s = clean(text).lower()
    if not s:
        return None
    # longest match first so 'plug-in-hybrid' wins over 'hybrid'
    for key in sorted(FUELS, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", s):
            return FUELS[key]
    return None


CONDITIONS = [
    ("beschädigt", "Beschädigt"),
    ("beschaedigt", "Beschädigt"),
    ("unfallfahrzeug", "Beschädigt"),
    ("unfallschaden", "Beschädigt"),
    ("unfallwagen", "Beschädigt"),
    ("unfallfrei", "Unfallfrei"),
]


def parse_condition(text: str | None) -> str | None:
    """'Beschädigt • Unfallfahrzeug' -> 'Beschädigt' ; 'Unfallfrei' -> 'Unfallfrei'."""
    s = clean(text).lower()
    if not s:
        return None
    for key, label in CONDITIONS:
        if key in s:
            return label
    return None


def parse_gearbox(text: str | None) -> str | None:
    s = clean(text).lower()
    if not s:
        return None
    for key in sorted(GEARBOXES, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", s):
            return GEARBOXES[key]
    return None


def detect_model(title: str, make: str | None = None, model: str | None = None) -> str | None:
    """Map a listing title to one of our tracked models."""
    hay = clean(" ".join(filter(None, [make, model, title]))).lower()
    for alias, canonical in MODEL_ALIASES.items():
        if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", hay):
            return canonical
    return None


def parse_location(text: str | None) -> tuple[str | None, str | None]:
    """'85375 Neufahrn b. Freising' -> ('85375', 'Neufahrn b. Freising')."""
    s = clean(text)
    m = re.search(r"\b(\d{5})\s+([^|,]+)", s)
    if m:
        return m.group(1), clean(m.group(2))
    return None, None
