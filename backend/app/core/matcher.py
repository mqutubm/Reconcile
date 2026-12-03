"""
Three-Way Matching Engine for Reconcile.
Links:
1. Invoice to Purchase Order (Exact PO# -> Fuzzy Vendor + Amount + Date)
2. Payment to Invoice (Exact Reference -> Proximity Vendor + Amount + Date)
"""

from typing import Optional, Tuple, List, Dict, Any
from datetime import datetime
from rapidfuzz import fuzz
from .money import is_within_tolerance


def parse_iso_date(d_str: Optional[str]) -> Optional[datetime]:
    if not d_str:
        return None
    try:
        return datetime.strptime(d_str[:10], "%Y-%m-%d")
    except Exception:
        return None


def match_invoice_to_po(
    invoice_dict: Dict[str, Any],
    po_list: List[Dict[str, Any]],
    tolerance_pct: float = 1.0,
    min_tolerance_paise: int = 1000
) -> Tuple[Optional[Dict[str, Any]], str, float]:
    """
    Match an invoice to the best candidate PO.
    Returns: (matched_po, match_method, match_confidence)
    Method can be: 'EXACT_PO_NUMBER', 'FUZZY_VENDOR_AMOUNT_DATE', or 'NONE'
    """
    po_ref = invoice_dict.get("po_number_reference", "")
    inv_vendor = invoice_dict.get("vendor_normalized", "")
    inv_amount = invoice_dict.get("total_amount_paise", 0)
    inv_date = parse_iso_date(invoice_dict.get("invoice_date"))

    # Step 1: Exact PO Number Match
    if po_ref:
        clean_ref = po_ref.strip().upper()
        for po in po_list:
            if po.get("po_number", "").strip().upper() == clean_ref:
                return po, "EXACT_PO_NUMBER", 1.0

    # Step 2: Fuzzy matching when PO number is missing or wrong
    best_po = None
    best_score = 0.0

    for po in po_list:
        po_vendor = po.get("vendor_normalized", "")
        po_amount = po.get("total_amount_paise", 0)
        po_date = parse_iso_date(po.get("po_date"))

        # Vendor similarity (0.0 to 1.0)
        vendor_sim = fuzz.token_sort_ratio(inv_vendor.lower(), po_vendor.lower()) / 100.0

        # Amount similarity (1.0 if identical or within tolerance, decays with distance)
        if po_amount > 0 and inv_amount > 0:
            diff_ratio = abs(inv_amount - po_amount) / float(max(inv_amount, po_amount))
            amount_sim = max(0.0, 1.0 - diff_ratio)
        else:
            amount_sim = 0.0

        # Date proximity (PO usually precedes or equals invoice, within 60 days)
        date_sim = 0.5
        if inv_date and po_date:
            days_diff = (inv_date - po_date).days
            if 0 <= days_diff <= 60:
                date_sim = 1.0 - (days_diff / 120.0)
            elif -7 <= days_diff < 0:
                # Slight grace period for simultaneous issue
                date_sim = 0.8
            else:
                date_sim = max(0.0, 1.0 - (abs(days_diff) / 180.0))

        # Weighted composite score
        composite = (vendor_sim * 0.45) + (amount_sim * 0.40) + (date_sim * 0.15)

        # High vendor similarity requirement for a fuzzy match
        if vendor_sim >= 0.70 and composite > best_score:
            best_score = composite
            best_po = po

    # Only accept fuzzy match if score exceeds minimum confidence threshold
    if best_po and best_score >= 0.68:
        return best_po, "FUZZY_VENDOR_AMOUNT_DATE", round(best_score, 3)

    return None, "NONE", 0.0


def match_payment_to_invoice(
    payment_dict: Dict[str, Any],
    invoice_list: List[Dict[str, Any]],
    tolerance_pct: float = 1.0,
    min_tolerance_paise: int = 1000
) -> Tuple[Optional[Dict[str, Any]], str, float]:
    """
    Match a payment to the best candidate invoice.
    Returns: (matched_invoice, match_method, match_confidence)
    """
    inv_ref = payment_dict.get("invoice_reference", "")
    pay_vendor = payment_dict.get("vendor_normalized", "")
    pay_amount = payment_dict.get("amount_paid_paise", 0)
    pay_date = parse_iso_date(payment_dict.get("payment_date"))

    # Step 1: Exact Invoice Reference Match
    if inv_ref:
        clean_ref = inv_ref.strip().upper()
        for inv in invoice_list:
            if inv.get("invoice_number", "").strip().upper() == clean_ref:
                return inv, "EXACT_INVOICE_NUMBER", 1.0

    # Step 2: Fuzzy Proximity (vendor, amount, date)
    best_inv = None
    best_score = 0.0

    for inv in invoice_list:
        inv_vendor = inv.get("vendor_normalized", "")
        inv_amount = inv.get("total_amount_paise", 0)
        inv_date = parse_iso_date(inv.get("invoice_date"))

        vendor_sim = fuzz.token_sort_ratio(pay_vendor.lower(), inv_vendor.lower()) / 100.0

        if inv_amount > 0 and pay_amount > 0:
            diff_ratio = abs(pay_amount - inv_amount) / float(max(pay_amount, inv_amount))
            amount_sim = max(0.0, 1.0 - diff_ratio)
        else:
            amount_sim = 0.0

        date_sim = 0.5
        if pay_date and inv_date:
            days_diff = (pay_date - inv_date).days
            if 0 <= days_diff <= 90:
                date_sim = 1.0 - (days_diff / 180.0)
            else:
                date_sim = max(0.0, 1.0 - (abs(days_diff) / 180.0))

        composite = (vendor_sim * 0.50) + (amount_sim * 0.40) + (date_sim * 0.10)

        if vendor_sim >= 0.75 and composite > best_score:
            best_score = composite
            best_inv = inv

    if best_inv and best_score >= 0.72:
        return best_inv, "PROXIMITY_VENDOR_AMOUNT_DATE", round(best_score, 3)

    return None, "NONE", 0.0
