import os

from dotenv import load_dotenv

load_dotenv()

# ── Edit these ────────────────────────────────────────────────────────────────

QUERIES = [
    "your first search query here",
    "your second search query here",
    "your third search query here",
]

COUNTRIES = [
    ("US", "United States"),
    ("GB", "United Kingdom"),
    ("DE", "Germany"),
    ("FR", "France"),
    ("ES", "Spain"),
    ("IT", "Italy"),
    ("NL", "Netherlands"),
    ("PL", "Poland"),
    ("SE", "Sweden"),
    ("NO", "Norway"),
    ("DK", "Denmark"),
    ("FI", "Finland"),
    ("PT", "Portugal"),
    ("BE", "Belgium"),
    ("CH", "Switzerland"),
    ("AT", "Austria"),
    ("CA", "Canada"),
    ("AU", "Australia"),
    ("IN", "India"),
    ("JP", "Japan"),
    ("KR", "South Korea"),
    ("SG", "Singapore"),
    ("BR", "Brazil"),
    ("MX", "Mexico"),
    ("AR", "Argentina"),
    ("ZA", "South Africa"),
    ("NG", "Nigeria"),
    ("AE", "United Arab Emirates"),
    ("IL", "Israel"),
    ("TR", "Turkey"),
]

# ── Loaded from .env — do not edit here ──────────────────────────────────────

SEARCH_ENGINE_DOMAIN = os.environ["SEARCH_ENGINE_DOMAIN"]
MAX_RESULTS = int(os.environ.get("MAX_RESULTS", 10))
