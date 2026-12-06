"""Work out which Indian state a vacancy belongs to.

The dataset has `state` and `state_code`. Leaving both as "All India" makes the
most useful filter in the whole file useless, so every row is placed against the
official state and union-territory list.

Aliases are deliberately conservative. "UP" is also an English word, so it only
counts as a leading token; "goa" must not match inside "goalkeeper".
"""

from __future__ import annotations

import re

# (code, official name) — the 36 states and union territories.
STATES: list[tuple[str, str]] = [
    ("AP", "Andhra Pradesh"),
    ("AR", "Arunachal Pradesh"),
    ("AS", "Assam"),
    ("BR", "Bihar"),
    ("CG", "Chhattisgarh"),
    ("GA", "Goa"),
    ("GJ", "Gujarat"),
    ("HR", "Haryana"),
    ("HP", "Himachal Pradesh"),
    ("JH", "Jharkhand"),
    ("KA", "Karnataka"),
    ("KL", "Kerala"),
    ("MP", "Madhya Pradesh"),
    ("MH", "Maharashtra"),
    ("MN", "Manipur"),
    ("ML", "Meghalaya"),
    ("MZ", "Mizoram"),
    ("NL", "Nagaland"),
    ("OD", "Odisha"),
    ("PB", "Punjab"),
    ("RJ", "Rajasthan"),
    ("SK", "Sikkim"),
    ("TN", "Tamil Nadu"),
    ("TS", "Telangana"),
    ("TR", "Tripura"),
    ("UP", "Uttar Pradesh"),
    ("UK", "Uttarakhand"),
    ("WB", "West Bengal"),
    ("AN", "Andaman and Nicobar Islands"),
    ("CH", "Chandigarh"),
    ("DD", "Dadra and Nagar Haveli and Daman and Diu"),
    ("DL", "Delhi"),
    ("JK", "Jammu and Kashmir"),
    ("LA", "Ladakh"),
    ("LD", "Lakshadweep"),
    ("PY", "Puducherry"),
]

NAME_BY_CODE = {code: name for code, name in STATES}

ALIASES: dict[str, str] = {
    # states and UTs
    "andhra": "AP", "arunachal": "AR", "assam": "AS", "bihar": "BR",
    "chhattisgarh": "CG", "chattisgarh": "CG", "goa": "GA", "gujarat": "GJ",
    "haryana": "HR", "himachal": "HP", "jharkhand": "JH", "karnataka": "KA",
    "kerala": "KL", "madhya pradesh": "MP", "maharashtra": "MH", "manipur": "MN",
    "meghalaya": "ML", "mizoram": "MZ", "nagaland": "NL", "odisha": "OD",
    "orissa": "OD", "puducherry": "PY", "pondicherry": "PY", "punjab": "PB",
    "rajasthan": "RJ", "sikkim": "SK", "tamil nadu": "TN", "tamilnadu": "TN",
    "telangana": "TS", "tripura": "TR", "uttar pradesh": "UP",
    "uttarakhand": "UK", "west bengal": "WB", "andaman": "AN",
    "chandigarh": "CH", "dadra": "DD", "daman": "DD", "delhi": "DL",
    "jammu": "JK", "kashmir": "JK", "ladakh": "LA", "lakshadweep": "LD",
    # cities
    "bengaluru": "KA", "bangalore": "KA", "mumbai": "MH", "pune": "MH",
    "nagpur": "MH", "chennai": "TN", "hyderabad": "TS", "kolkata": "WB",
    "lucknow": "UP", "noida": "UP", "varanasi": "UP", "prayagraj": "UP",
    "kanpur": "UP", "meerut": "UP", "dehradun": "UK", "patna": "BR",
    "jaipur": "RJ", "bhopal": "MP", "ranchi": "JH", "bhubaneswar": "OD",
    "guwahati": "AS", "kochi": "KL", "ahmedabad": "GJ", "gurugram": "HR",
    "gurgaon": "HR",
    # recruitment boards whose name carries the state
    "upsssc": "UP", "uppsc": "UP", "upessc": "UP", "uksssc": "UK",
    "dsssb": "DL", "jkssb": "JK", "tnrd": "TN", "tnpsc": "TN",
    "mppsc": "MP", "mppgcl": "MP", "bspsc": "BR", "bseb": "BR", "bssc": "BR",
    "rpsc": "RJ", "rsmssb": "RJ", "ossc": "OD", "opsc": "OD", "wbpsc": "WB",
    "pspcl": "PB", "hpsc": "HR", "kpsc": "KA", "kea": "KA", "appsc": "AP",
    "slprb": "AP", "tspsc": "TS", "kseb": "KL", "mahatransco": "MH",
}

_PATTERN = re.compile(
    "|".join(
        rf"\b{re.escape(alias)}\b"
        for alias in sorted(ALIASES, key=len, reverse=True)
    )
)

# "UP" is an English word too, so it only counts as a leading token:
# "UP Ayodhya ECCE" yes, "Upper Division Clerk" no.
_UP_PREFIX = re.compile(r"\bup\s+(?=[a-z])")
_UP_SKIP = {"sc", "scs", "st", "stp", "ssc", "board", "government"}


def detect(text: str) -> tuple[str, str]:
    """Return (state_name, state_code), or ("All India", "") when nothing matches."""
    haystack = re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower())
    haystack = re.sub(r"\s+", " ", haystack).strip()
    if not haystack:
        return "All India", ""

    up = _UP_PREFIX.search(haystack)
    match = _PATTERN.search(haystack)

    if up and (match is None or up.start() <= match.start()):
        following = haystack[up.end():].split(" ", 1)[0]
        if following not in _UP_SKIP:
            return NAME_BY_CODE["UP"], "UP"

    if not match:
        return "All India", ""

    code = ALIASES[match.group(0).strip()]
    return NAME_BY_CODE[code], code
