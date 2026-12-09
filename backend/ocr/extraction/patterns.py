
import re

I = re.IGNORECASE

# Batch number labels
BATCH_RE = re.compile(
    r"(?:"
    r"\bBATCH\s*(?:NO\.?|NUMBER|#)?"
    r"|\bB\.?\s*NO\.?"
    r"|\bB\.?\s*N\.?"
    r"|\bB\s*/\s*N"
    r"|\bLOT\s*(?:NO\.?|NUMBER|#)?"
    r")"
    r"\s*[:.\-]?\s*(?P<val>[A-Z0-9][A-Z0-9/\-]{2,20})",
    I,
)

# Expiry date labels
EXP_LABEL = (
    r"\b(?:EXP(?:IRY)?\.?\s*(?:DATE|DT)?\.?|"
    r"EXPIRES?|USE\s+BEFORE|BEST\s+BEFORE)\b"
)

# Manufacturing date labels
MFG_LABEL = (
    r"\b(?!(?:MFG|MFD)\.?\s*LIC\b)"
    r"(?:MFG\.?\s*(?:DATE|DT)?\.?|"
    r"MFD\.?\s*(?:DATE|DT)?\.?|"
    r"MANUFACTURING\s+DATE|"
    r"DATE\s+OF\s+MFG|"
    r"DATE\s+OF\s+MANUFACTURE|"
    r"DOM)\b"
)

EXP_RE = re.compile(EXP_LABEL + r"\s*[:.\-]?\s*(?P<tail>.{0,35})", I)
MFG_RE = re.compile(MFG_LABEL + r"\s*[:.\-]?\s*(?P<tail>.{0,35})", I)

# Supported date formats
DATE_TOKEN_RE = re.compile(
    r"\d{4}\s*[/\-.]\s*\d{1,2}"
    r"|\d{1,2}\s*[/\-. ]\s*\d{2,4}"
    r"|[A-Z]{3,9}\.?\s*[/\-. ]?\s*\d{2,4}",
    I,
)

# Labels excluded from brand-name detection
LABEL_RE = re.compile(
    r"\b(?:BATCH|LOT|EXP|EXPIRY|MFG|MFD|MRP|"
    r"COMPOSITION|MANUFACTURER|MANUFACTURED|"
    r"MARKETED|DOSAGE|STORE|TABLET|CAPSULE|"
    r"LICENCE|LICENSE|STRENGTH)\b",
    I,
)

# MRP patterns
MRP_LABEL_RE = re.compile(
    r"\bM\s*\.?\s*R\s*\.?\s*P\s*\.?"
    r"\s*(?:RS\.?|INR|₹)?\s*"
    r"(?P<num>\d[\d,]*(?:\.\d{1,2})?)",
    I,
)

MRP_RS_RE = re.compile(
    r"(?:RS\.?|INR|₹)\s*"
    r"(?P<num>\d[\d,]*(?:\.\d{1,2})?)",
    I,
)

# Medicine strengths
STRENGTH_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*"
    r"(?:mg|mcg|g|ml|iu|%|units?)"
    r"(?:\s*\+\s*\d+(?:\.\d+)?\s*"
    r"(?:mg|mcg|g|ml|iu|%|units?))*",
    I,
)

# Generic name / composition
GENERIC_RE = re.compile(
    r"\b(?:EACH[\w\s]{0,40}?CONTAINS|"
    r"COMPOSITION|COMPOSITION:|"
    r"ACTIVE\s+INGREDIENTS?|"
    r"CONTAINS)\s*[:\-]?\s*"
    r"(?P<val>[A-Z][A-Za-z ,.()+\-]{2,100})",
    I,
)

# Manufacturer labels
MFR_RE = re.compile(
    r"\b(?:MANUFACTURED\s+BY|"
    r"MANUFACTURED\s+AT|"
    r"MFD\.?\s*BY|MFG\.?\s*BY)"
    r"\s*[:\-]?\s*(?P<tail>.+)",
    I,
)

# Marketer labels
MKT_RE = re.compile(
    r"\b(?:MARKETED\s+BY|"
    r"MKTD?\.?\s*BY|"
    r"MARKETED\s+AND\s+DISTRIBUTED\s+BY|"
    r"MANUFACTURED\s+FOR)"
    r"\s*[:\-]?\s*(?P<tail>.+)",
    I,
)

CUT_RE = re.compile(
    r"\b(?:MARKETED|MKTD?|MANUFACTURED|"
    r"MFD|MFG|PLOT|VILLAGE|ROAD|RD|"
    r"STREET|INDUSTRIAL|AREA)\b",
    I,
)

# Manufacturing licence
LIC_RE = re.compile(
    r"\b(?:MFG\.?\s*LIC(?:ENCE|ENSE)?\.?|"
    r"M\.?\s*L\.?\s*(?:NO\.?)?|"
    r"MANUFACTURING\s+LIC(?:ENCE|ENSE)|"
    r"LIC(?:ENCE|ENSE)\s*(?:NO\.?|NUMBER)?)"
    r"\s*(?:NO\.?)?\s*[:.\-]?\s*"
    r"(?P<val>[A-Z0-9][A-Z0-9/\-]{2,24})",
    I,
)

FORMS = {
    "tablet": "Tablet",
    "tablets": "Tablet",
    "capsule": "Capsule",
    "capsules": "Capsule",
    "syrup": "Syrup",
    "suspension": "Suspension",
    "injection": "Injection",
    "ointment": "Ointment",
    "cream": "Cream",
    "drops": "Drops",
    "gel": "Gel",
    "inhaler": "Inhaler",
    "sachet": "Sachet",
    "powder": "Powder",
    "lotion": "Lotion",
    "spray": "Spray",
    "dispersible": "Dispersible",
}

FORM_RE = re.compile(
    r"\b(" + "|".join(FORMS) + r")\b",
    I,
)
