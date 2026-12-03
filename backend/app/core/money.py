"""
Money handling utilities for Reconcile.
Design Principle:
Money is handled exactly. Amounts are stored as whole paise (integers), never floating-point numbers,
to avoid rounding errors. 1 Rupee = 100 paise.
"""

from typing import Union
import re


def rupees_to_paise(amount: Union[int, float, str, None]) -> int:
    """
    Convert a rupee amount (int, float, or string like 'Rs. 50,000.50' or '₹1,200')
    to integer paise.
    """
    if amount is None:
        return 0
    if isinstance(amount, int):
        return amount * 100
    if isinstance(amount, float):
        return int(round(amount * 100))
    
    # Process string
    clean_str = str(amount).strip()
    # Remove text like 'Rs.', 'INR', '₹', alphabetic characters, commas, and currency symbols
    clean_str = re.sub(r'[A-Za-z₹,\s]', '', clean_str)
    
    # If there are multiple periods, keep only the last one as decimal point
    if clean_str.count('.') > 1:
        parts = clean_str.split('.')
        clean_str = "".join(parts[:-1]) + "." + parts[-1]

    # Remove any remaining non-digit non-decimal non-minus chars
    clean_str = re.sub(r'[^\d.-]', '', clean_str)
    if not clean_str or clean_str == '-' or clean_str == '.':
        return 0
    
    try:
        val = float(clean_str)
        return int(round(val * 100))
    except ValueError:
        return 0


def paise_to_rupees(paise: int) -> float:
    """Convert integer paise to float rupees (for display/export only)."""
    return round(paise / 100.0, 2)


def format_currency_inr(paise: int, include_symbol: bool = True) -> str:
    """
    Format paise as Indian Rupee string: e.g. 5200000 paise -> '₹52,000.00'.
    Handles Indian numbering system commas (lakhs, crores).
    """
    is_negative = paise < 0
    paise_abs = abs(paise)
    rupees = paise_abs // 100
    p = paise_abs % 100
    
    # Format whole rupees with Indian comma grouping
    s_rupees = str(rupees)
    if len(s_rupees) > 3:
        last_three = s_rupees[-3:]
        remaining = s_rupees[:-3]
        # Group by 2s
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted_rupees = ",".join(groups) + "," + last_three
    else:
        formatted_rupees = s_rupees
    
    formatted = f"{formatted_rupees}.{p:02d}"
    prefix = "- " if is_negative else ""
    sym = "₹" if include_symbol else "Rs. "
    return f"{prefix}{sym}{formatted}"


def is_within_tolerance(
    expected_paise: int,
    actual_paise: int,
    tolerance_pct: float = 1.0,
    min_tolerance_paise: int = 1000  # Default Rs. 10 (1000 paise)
) -> bool:
    """
    Check if actual value is within allowed tolerance from expected value.
    Tolerance is max(tolerance_pct% of expected, min_tolerance_paise).
    """
    diff_paise = abs(expected_paise - actual_paise)
    allowed_paise = max(
        int(round(abs(expected_paise) * (tolerance_pct / 100.0))),
        min_tolerance_paise
    )
    return diff_paise <= allowed_paise


def calculate_tolerance_threshold_paise(
    base_paise: int,
    tolerance_pct: float = 1.0,
    min_tolerance_paise: int = 1000
) -> int:
    """Calculate the maximum allowable difference in paise."""
    return max(
        int(round(abs(base_paise) * (tolerance_pct / 100.0))),
        min_tolerance_paise
    )
