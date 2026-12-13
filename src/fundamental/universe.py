"""
Universe (54 historical VN30 tickers: 49 in Khoa's Alpha package + 5 historical delisted/moved)
and statement_type rules for the fundamental workstream.

statement_type is NOT taken from the team's sector mapping (not yet delivered); it is derived
from the BCTC template CafeF actually returns, which is the property that matters for parsing:
    - bank      : balance summary contains bank items (TienChoVay / TienGui / VonQui)
    - insurance : income summary contains ThuPhiBaoHiem
    - securities: explicit list below (summary template is the same as corporate)
    - corporate : everything else
"""
UNIVERSE = [
    "ACB", "BCM", "BID", "BMP", "BVH", "CII", "CTG", "DHG", "FPT", "GAS",
    "GVR", "HDB", "HPG", "KBC", "MBB", "MSN", "MWG", "PLX", "POW", "PVD",
    "SAB", "SHB", "SSB", "SSI", "STB", "TCB", "TPB", "VCB", "VHM", "VIB",
    "VIC", "VJC", "VNM", "VPB", "VRE",
    "NVL", "PDR", "KDH", "REE", "SBT", "PNJ", "ROS", "FLC", "CTD", "HAG",
    "HNG", "ITA", "KDC", "DPM", "GMD", "HSG", "NT2", "TCH", "EIB",
]

SECURITIES_TICKERS = {"SSI"}
BANK_CODES = {"TienChoVay", "TienGui", "VonQui"}
INSURANCE_CODES = {"ThuPhiBaoHiem", "LoiNhuanBaoHiem"}


def detect_statement_type(ticker: str, summary_codes: set[str]) -> str:
    if ticker in SECURITIES_TICKERS:
        return "securities"
    if summary_codes & BANK_CODES:
        return "bank"
    if summary_codes & INSURANCE_CODES:
        return "insurance"
    return "corporate"
