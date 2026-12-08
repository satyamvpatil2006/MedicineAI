import re

I = re.IGNORECASE

# Batch labels: Batch No., B.No., Lot, BN, etc.
# The captured value must contain a digit (validated later).
BATCH_RE = re.compile(
    r"(?:\bB\.?\s?NO\.?|\bBATCH\s*(?:NO\.?|NUMBER|#)?|\bLOT\s*(?:NO\.?)?|\bB\.?N\.?)"
    r"\s*[:.\-]?\s*(?P<val>[A-Z0-9][A-Z0-9\-/]{2,14})",
    I,
)

# Expiry date labels.
EXP_LABEL = r"\b(?:EXP(?:IRY)?\.?\s*(?:DATE|DT)?\.?|EXPIRES?|USE\s+BEFORE|BEST\s+BEFORE)"

# Manufacturing date labels. Excludes Mfg. Lic. No.
MFG_LABEL = (
    r"\b(?:MFG(?!\.?\s*LIC)\.?\s*(?:DATE|DT)?\.?|MFD\.?\s*(?:DATE|DT)?\.?"
    r"|MANUFACTURING\s+DATE|DATE\s+OF\s+MFG)"
)

EXP_RE = re.compile(EXP_LABEL + r"\s*[:.\-]?\s*(?P<tail>.{0,25})", I)
MFG_RE = re.compile(MFG_LABEL + r"\s*[:.\-]?\s*(?P<tail>.{0,25})", I)

# Recognizes supported month/year tokens.
DATE_TOKEN_RE = re.compile(
    r"\d{4}\s*[/\-.]\s*\d{1,2}"
    r"|\d{1,2}\s*[/\-. ]\s*\d{2,4}"
    r"|[A-Z]{3,9}\.?\s*[/\-. ]?\s*\d{2,4}",
    I,
)

# Words that should not be mistaken for a medicine's brand name.
LABEL_RE = re.compile(
    r"\b(?:BATCH|LOT|EXP|EXPIRY|MFG|MFD|MRP|COMPOSITION|"
    r"MANUFACTURER|MARKETED|DOSAGE|STORE|TABLET|CAPSULE)\b",
    I,
)

# MRP patterns: labelled price first, then Rs./₹ price
MRP_LABEL_RE = re.compile(
    r"\bM\.?\s*R\.?\s*P\.?\s*(?:RS\.?|₹)?\s*"
    r"(?P<num>\d[\d,]*(?:\.\d{1,2})?)",
    I,
)

MRP_RS_RE = re.compile(
    r"(?:RS\.?|₹)\s*(?P<num>\d[\d,]*(?:\.\d{1,2})?)",
    I,
)

# Medicine strengths such as 500 mg, 500mg + 125mg
STRENGTH_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu|%)(?:\s*\+\s*"
    r"\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu|%))?",
    I,
)

# Generic medicine name after composition/contains labels
GENERIC_RE = re.compile(
    r"\b(?:EACH[\w\s]{0,40}?CONTAINS|COMPOSITION)\s*[:\-]?\s*"
    r"(?P<val>[A-Z][A-Za-z ,.()+\-]{3,80}?)(?=\s*\d|\s*$)",
    I,
)

MFR_RE = re.compile(
    r"\b(?:MANUFACTURED\s+BY|MFD\.?\s*BY|MFG\.?\s*BY)"
    r"\s*[:\-]?\s*(?P<tail>.+)",
    I,
)

MKT_RE = re.compile(
    r"\b(?:MARKETED\s+BY|MKTD?\.?\s*BY|MANUFACTURED\s+FOR)"
    r"\s*[:\-]?\s*(?P<tail>.+)",
    I,
)

CUT_RE = re.compile(
    r"\b(?:MARKETED|MKTD?|MANUFACTURED|MFD|MFG|PLOT|VILLAGE|"
    r"ROAD|RD|STREET|INDUSTRIAL|AREA)\b",
    I,
)

LIC_RE = re.compile(
    r"\b(?:MFG\.?\s*LIC(?:ENCE|ENSE)?\.?|M\.?\s?L\.?\s*NO\.?|"
    r"MANUFACTURING\s+LIC(?:ENCE|ENSE)?)"
    r"\s*(?:NO\.?)?\s*[:.\-]?\s*"
    r"(?P<val>[A-Z0-9][A-Z0-9/\-]{3,24})",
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
}

FORM_RE = re.compile(r"\b(" + "|".join(FORMS) + r")\b", I)