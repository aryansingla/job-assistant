"""Extract salary strings and numeric floors from postings."""
from __future__ import annotations

import html
import re
from typing import Optional

_SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹", "CAD": "CA$", "AUD": "A$"}
_NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
_CCY = r"(?:US\$|CA\$|A\$|[$€£₹]|USD|EUR|GBP|INR|CAD|AUD)"
_NOT_MILLIONS = r"(?!\d|,\d|\.\d)(?!\s?(?:[mMbB]\b|million|billion))"
_RANGE = re.compile(
    rf"(?P<c1>{_CCY})\s?(?P<a>{_NUM})\s?(?P<ka>[kK]\b)?{_NOT_MILLIONS}"
    rf"\s*(?:-|–|—|to|and)\s*"
    rf"(?P<c2>{_CCY})?\s?(?P<b>{_NUM})\s?(?P<kb>[kK]\b)?{_NOT_MILLIONS}"
    rf"(?:\s?(?P<code>USD|EUR|GBP|INR|CAD|AUD)\b)?"
    rf"(?P<tail>[^.\n]{{0,25}})",
    re.I,
)
_LPA = re.compile(
    r"(?:₹|INR|Rs\.?)?\s?(?P<a>\d+(?:\.\d+)?)\s*(?:(?:-|–|—|to)\s*(?P<b>\d+(?:\.\d+)?)\s*)?(?:LPA|lakhs?(?:\s+per\s+annum)?)\b",
    re.I,
)
_USD_K = re.compile(
    r"(?P<a>\d{2,3})\s?[-–—to]+\s?(?P<b>\d{2,3})\s?[kK]\b(?:\s*(?:USD|dollars?))?",
    re.I,
)


def _to_number(raw: str, k: str | None) -> float:
    value = float(raw.replace(",", ""))
    return value * 1000 if k else value


def _money(value: float, currency: str) -> str:
    cur = (currency or "").upper()
    if cur == "INR" and value >= 100000:
        return f"₹{value / 100000:g} LPA"
    sym = _SYMBOL.get(cur)
    body = f"{value:,.0f}"
    return f"{sym}{body}" if sym else f"{body} {cur}".strip()


def _clean(value) -> str:
    text = re.sub(r"<[^>]+>", " ", html.unescape(str(value or "")))
    return re.sub(r"\s+", " ", text).strip()[:120]


def from_ashby(item: dict) -> str:
    comp = item.get("compensation") or {}
    if not isinstance(comp, dict):
        return ""
    for key in ("compensationTierSummary", "scrapeableCompensationSalarySummary"):
        text = _clean(comp.get(key))
        if text:
            return text
    return ""


def from_text(text: str) -> str:
    blob = _clean(text)
    m = _LPA.search(blob)
    if m:
        a = float(m.group("a"))
        b = float(m.group("b")) if m.group("b") else a
        return f"₹{a:g} – ₹{b:g} LPA" if a != b else f"₹{a:g} LPA"
    m = _RANGE.search(blob)
    if m:
        c1 = m.group("c1") or m.group("code") or "USD"
        cur = "INR" if "₹" in c1 or "INR" in c1.upper() else (
            "USD" if "$" in c1 or "USD" in c1.upper() else c1.upper().replace("US$", "USD")
        )
        if cur in {"$", "US$"}:
            cur = "USD"
        a = _to_number(m.group("a"), m.group("ka"))
        b = _to_number(m.group("b"), m.group("kb"))
        return f"{_money(a, cur)} – {_money(b, cur)}"
    m = _USD_K.search(blob)
    if m:
        return f"${int(m.group('a')) * 1000:,} – ${int(m.group('b')) * 1000:,}"
    return ""


def parse_floors(text: str) -> tuple[Optional[float], Optional[float]]:
    """Return (inr_lpa_mid_or_min, usd_yearly_mid_or_min) if detectable."""
    blob = _clean(text)
    inr = None
    usd = None
    m = _LPA.search(blob)
    if m:
        a = float(m.group("a"))
        b = float(m.group("b")) if m.group("b") else a
        inr = min(a, b)
    m = _RANGE.search(blob)
    if m:
        c1 = (m.group("c1") or m.group("code") or "").upper()
        a = _to_number(m.group("a"), m.group("ka"))
        b = _to_number(m.group("b"), m.group("kb"))
        lo = min(a, b)
        if "₹" in c1 or "INR" in c1:
            inr = lo / 100000 if lo >= 1000 else lo
        elif "$" in c1 or "USD" in c1 or "US$" in c1:
            usd = lo
    m = _USD_K.search(blob)
    if m and usd is None:
        usd = min(int(m.group("a")), int(m.group("b"))) * 1000
    return inr, usd
