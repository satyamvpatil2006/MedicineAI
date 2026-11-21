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