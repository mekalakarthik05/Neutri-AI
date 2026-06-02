"""
NutriAI OCR Engine
Extracts health marker values from uploaded PDF blood reports.

Primary:   PyMuPDF (fitz)  — fast, reliable text extraction
Fallback:  pdfplumber      — alternative text extraction
If both fail, returns graceful error message.

Supported markers:
    hemoglobin, blood_sugar, vitamin_d, vitamin_b12,
    cholesterol, iron_ferritin, tsh, calcium, protein
"""
import re
import os
import uuid

try:
    import fitz as _fitz          # PyMuPDF
    _FITZ_OK = True
except ImportError:
    _FITZ_OK = False

try:
    import pdfplumber as _pdfplumber  # Optional fallback
    _PLUMBER_OK = True
except ImportError:
    _PLUMBER_OK = False


# ── Regex separator ──────────────────────────────────────────────
# Indian lab PDFs use both space-aligned tables AND colon/dash formats
# Example table row: "Haemoglobin (Hb)    11.2    g/dL    12.0-15.5"
# Example colon row: "Haemoglobin: 11.2 g/dL"
_SEP = r"[\s:\-]+"   # one or more of: whitespace, colon, dash


# ── Blood marker patterns ────────────────────────────────────────
# Each entry: (field_name, [regex_patterns], validator_fn)
# Applied to lowercase text via re.search
_PATTERNS = [
    ("hemoglobin", [
        r"h(?:ae)?moglobin\s*(?:\([^)]*\))?" + _SEP + r"(\d+\.?\d*)",
        r"\bhb\b\s*(?:\([^)]*\))?" + _SEP + r"(\d+\.?\d*)",
        r"h(?:ae)?moglobin[^\d]{0,30}(\d+\.?\d*)\s*g",
    ], lambda v: 3.0 <= v <= 25.0),

    ("blood_sugar", [
        r"(?:fasting\s*)?blood\s*sugar" + _SEP + r"(\d+\.?\d*)",
        r"blood\s*glucose" + _SEP + r"(\d+\.?\d*)",
        r"\bglucose" + _SEP + r"(\d+\.?\d*)",
        r"\bfbs\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 20.0 <= v <= 600.0),

    ("vitamin_d", [
        r"vitamin\s*d" + _SEP + r"(\d+\.?\d*)",
        r"25.{0,15}hydroxy.{0,15}vitamin\s*d" + _SEP + r"(\d+\.?\d*)",
        r"vit\.?\s*d\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 1.0 <= v <= 200.0),

    ("vitamin_b12", [
        r"vitamin\s*b\s*12" + _SEP + r"(\d+\.?\d*)",
        r"vit\.?\s*b\s*12\b" + _SEP + r"(\d+\.?\d*)",
        r"\bb12\b" + _SEP + r"(\d+\.?\d*)",
        r"cyanocobalamin" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 50.0 <= v <= 5000.0),

    ("cholesterol", [
        r"total\s*cholesterol" + _SEP + r"(\d+\.?\d*)",
        r"\bcholesterol\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 50.0 <= v <= 500.0),

    ("iron_ferritin", [
        r"(?:serum\s*)?ferritin" + _SEP + r"(\d+\.?\d*)",
        r"\biron\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 1.0 <= v <= 2000.0),

    ("tsh", [
        r"\btsh\b" + _SEP + r"(\d+\.?\d*)",
        r"thyroid\s*stimulating\s*hormone" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 0.01 <= v <= 100.0),

    ("calcium", [
        r"(?:serum\s*)?calcium" + _SEP + r"(\d+\.?\d*)",
        r"\bca\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 3.0 <= v <= 20.0),

    ("protein", [
        r"total\s*protein" + _SEP + r"(\d+\.?\d*)",
        r"serum\s*protein" + _SEP + r"(\d+\.?\d*)",
        r"\bprotein\b" + _SEP + r"(\d+\.?\d*)",
    ], lambda v: 2.0 <= v <= 15.0),
]


# ── Text extraction helpers ──────────────────────────────────────

def _extract_text_pymupdf(pdf_path: str) -> str:
    """Extract all text pages using PyMuPDF."""
    if not _FITZ_OK:
        raise ImportError("PyMuPDF (fitz) is not installed")
    doc  = _fitz.open(pdf_path)
    text = "".join(page.get_text() + "\n" for page in doc)
    doc.close()
    return text


def _extract_text_pdfplumber(pdf_path: str) -> str:
    """Extract all text pages using pdfplumber (fallback)."""
    if not _PLUMBER_OK:
        raise ImportError("pdfplumber is not installed")
    text = ""
    with _pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text += (page.extract_text() or "") + "\n"
    return text


def _parse_markers(text: str) -> dict:
    """
    Match all blood marker patterns against lowercase text.
    Returns {field_name: float_value} for each match found.
    First valid match per field wins.
    """
    extracted  = {}
    text_lower = text.lower()

    for field, patterns, validator in _PATTERNS:
        for pattern in patterns:
            m = re.search(pattern, text_lower)
            if m:
                try:
                    value = float(m.group(1))
                    if validator(value):
                        extracted[field] = value
                        break   # first valid match wins
                except (ValueError, IndexError):
                    continue

    return extracted


# ── Public API ───────────────────────────────────────────────────

def extract_from_pdf(pdf_path: str) -> dict:
    """
    Extract blood marker values from a PDF blood report file.

    Returns
    -------
    {
        "success":       bool,
        "extracted":     {"hemoglobin": 11.2, ...},
        "markers_found": int,
        "method":        "pymupdf" | "pdfplumber" | "none",
        "error":         str | None
    }
    """
    full_text = ""
    method    = "none"
    last_err  = None

    # Primary: PyMuPDF
    if _FITZ_OK:
        try:
            full_text = _extract_text_pymupdf(pdf_path)
            method    = "pymupdf"
        except Exception as e:
            last_err = str(e)

    # Fallback: pdfplumber
    if not full_text.strip() and _PLUMBER_OK:
        try:
            full_text = _extract_text_pdfplumber(pdf_path)
            method    = "pdfplumber"
        except Exception as e:
            last_err = str(e)

    if not full_text.strip():
        return {
            "success":       False,
            "extracted":     {},
            "markers_found": 0,
            "method":        method,
            "error":         last_err or "Could not extract text. PDF may be a scanned image."
        }

    extracted = _parse_markers(full_text)
    return {
        "success":       True,
        "extracted":     extracted,
        "markers_found": len(extracted),
        "method":        method,
        "error":         None
    }


def save_uploaded_pdf(file_storage, upload_dir: str) -> str:
    """
    Save an uploaded Flask FileStorage object to disk with a unique name.
    Returns the absolute path to the saved file.
    """
    os.makedirs(upload_dir, exist_ok=True)

    original  = file_storage.filename or "report.pdf"
    safe_name = re.sub(r"[^\w\-_.]", "_", original)
    if not safe_name.lower().endswith(".pdf"):
        safe_name += ".pdf"

    unique_path = os.path.join(upload_dir, f"{uuid.uuid4().hex[:8]}_{safe_name}")
    file_storage.save(unique_path)
    return unique_path
