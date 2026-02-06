"""Extract structured fields from OCR text output."""

import re
from dataclasses import dataclass, field


@dataclass
class ReceiptData:
    datum: str = "REVIEW"
    dodavatel: str = "REVIEW"
    ico: str = "REVIEW"
    suma: str = "REVIEW"
    mena: str = "REVIEW"
    typ: str = "Účtenka"
    status: str = "OK"
    ocr_raw: str = ""

    def __post_init__(self):
        review_fields = [self.datum, self.dodavatel, self.ico, self.suma, self.mena]
        if any(v == "REVIEW" for v in review_fields):
            self.status = "REVIEW"


def extract_date(text: str) -> str:
    """Extract date in common SK/CZ/ISO formats."""
    patterns = [
        r"\b(\d{1,2}\.\s?\d{1,2}\.\s?\d{4})\b",   # DD.MM.YYYY
        r"\b(\d{1,2}/\d{1,2}/\d{4})\b",             # DD/MM/YYYY
        r"\b(\d{4}-\d{2}-\d{2})\b",                  # YYYY-MM-DD
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).replace(" ", "")
    return "REVIEW"


def extract_amount(text: str) -> str:
    """Extract total amount from receipt."""
    keywords = [
        r"[Cc]elk(?:om|ová\s+suma)",
        r"[Ss]polu",
        r"[Tt]otal",
        r"[Kk]\s*úhrade",
        r"[Ss]účet",
        r"[Cc]elkem",
    ]
    for kw in keywords:
        pattern = kw + r"[:\s]*(\d[\d\s]*[.,]\d{2})"
        match = re.search(pattern, text)
        if match:
            return match.group(1).replace(" ", "").replace(",", ".")
    # Fallback: last number with decimals
    amounts = re.findall(r"(\d[\d\s]*[.,]\d{2})", text)
    if amounts:
        return amounts[-1].replace(" ", "").replace(",", ".")
    return "REVIEW"


def extract_ico(text: str) -> str:
    """Extract IČO (8-digit company ID)."""
    match = re.search(r"(?:IČO|ICO|IČ|IC)[:\s]*(\d{8})\b", text, re.IGNORECASE)
    if match:
        return match.group(1)
    return "REVIEW"


def extract_vendor(text: str) -> str:
    """Extract vendor name from the first non-empty lines."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    # Skip markdown headers and very short lines
    for line in lines[:5]:
        cleaned = re.sub(r"^[#|*\-]+\s*", "", line).strip()
        if len(cleaned) > 3 and not re.match(r"^\d", cleaned):
            return cleaned
    return "REVIEW"


def extract_currency(text: str) -> str:
    """Detect EUR or CZK currency."""
    if re.search(r"€|EUR", text, re.IGNORECASE):
        return "EUR"
    if re.search(r"Kč|CZK", text, re.IGNORECASE):
        return "CZK"
    return "REVIEW"


def extract_type(text: str) -> str:
    """Determine document type: Faktúra or Účtenka."""
    if re.search(r"[Ff]akt[úu]ra", text):
        return "Faktúra"
    return "Účtenka"


def extract_fields(ocr_text: str) -> ReceiptData:
    """Parse OCR text and return structured receipt data."""
    data = ReceiptData(
        datum=extract_date(ocr_text),
        dodavatel=extract_vendor(ocr_text),
        ico=extract_ico(ocr_text),
        suma=extract_amount(ocr_text),
        mena=extract_currency(ocr_text),
        typ=extract_type(ocr_text),
        ocr_raw=ocr_text,
    )
    return data
