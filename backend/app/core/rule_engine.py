"""
Deterministic Rule Engine for Discrepancy Detection.
Checks:
1. Amount mismatch between invoice and PO
2. Unit price mismatch
3. Quantity mismatch
4. Invoice with no matching PO
5. Duplicate invoices
6. Tax calculation errors (GST rates 5%, 12%, 18%, 28%)
7. Missing or partial payment past due date
8. Overpayment
Configurable tolerance stops harmless rounding differences.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from rapidfuzz import fuzz
from .money import is_within_tolerance, format_currency_inr


def evaluate_discrepancies(
    invoice: Dict[str, Any],
    matched_po: Optional[Dict[str, Any]],
    linked_payments: List[Dict[str, Any]],
    all_invoices: List[Dict[str, Any]],
    tolerance_pct: float = 1.0,
    min_tolerance_paise: int = 1000,
    gst_allowed_rates: Optional[List[int]] = None
) -> List[Dict[str, Any]]:
    """
    Run all 8 deterministic rules on an invoice against its PO and payments.
    Returns a list of structured discrepancy records.
    """
    discrepancies: List[Dict[str, Any]] = []
    gst_rates = gst_allowed_rates or [5, 12, 18, 28]
    inv_total = invoice.get("total_amount_paise", 0)
    inv_num = invoice.get("invoice_number", "Unknown")
    inv_vendor = invoice.get("vendor_normalized", "")

    # ----------------------------------------------------
    # Rule 1: Invoice with no matching PO
    # ----------------------------------------------------
    if not matched_po:
        discrepancies.append({
            "discrepancy_type": "UNMATCHED_PO",
            "severity": "HIGH",
            "severity_score": 0.85,
            "expected_value": "Valid Purchase Order link",
            "received_value": f"Invoice {inv_num} without matching PO",
            "gap_paise": inv_total,
            "affected_line_or_field": "PO Reference",
            "suggested_action": "Hold payment and request approved Purchase Order from procurement"
        })
        # If no PO exists, we cannot compare PO lines or PO amount, but we still check duplicates and taxes
    else:
        po_total = matched_po.get("total_amount_paise", 0)
        po_num = matched_po.get("po_number", "Unknown")

        # ----------------------------------------------------
        # Rule 2: Amount mismatch between invoice and PO
        # ----------------------------------------------------
        if not is_within_tolerance(po_total, inv_total, tolerance_pct, min_tolerance_paise):
            gap = inv_total - po_total
            gap_pct = (abs(gap) / float(po_total) * 100.0) if po_total > 0 else 100.0
            severity = "CRITICAL" if gap_pct > 15.0 or abs(gap) > 5000000 else "HIGH" if gap_pct > 5.0 else "MEDIUM"
            
            discrepancies.append({
                "discrepancy_type": "AMOUNT_MISMATCH",
                "severity": severity,
                "severity_score": min(0.95, 0.4 + (gap_pct / 50.0)),
                "expected_value": format_currency_inr(po_total),
                "received_value": format_currency_inr(inv_total),
                "gap_paise": gap,
                "affected_line_or_field": f"Total Amount (PO: {po_num} vs INV: {inv_num})",
                "suggested_action": "Hold payment and request credit note from vendor" if gap > 0 else "Verify discount or partial billing"
            })

        # ----------------------------------------------------
        # Rule 3 & 4: Line item discrepancies (Unit Price & Quantity)
        # ----------------------------------------------------
        inv_lines = invoice.get("line_items", [])
        po_lines = matched_po.get("line_items", [])

        for idx, inv_item in enumerate(inv_lines):
            item_name = inv_item.get("item_name", f"Item {idx+1}")
            inv_qty = float(inv_item.get("quantity", 0))
            inv_price = int(inv_item.get("unit_price_paise", 0))

            # Find corresponding line in PO
            matched_po_item = None
            best_sim = 0.0
            for p_item in po_lines:
                sim = fuzz.token_sort_ratio(item_name.lower(), p_item.get("item_name", "").lower())
                if sim > best_sim and sim >= 65:
                    best_sim = sim
                    matched_po_item = p_item

            if matched_po_item:
                po_qty = float(matched_po_item.get("quantity", 0))
                po_price = int(matched_po_item.get("unit_price_paise", 0))

                # Unit price mismatch
                if not is_within_tolerance(po_price, inv_price, tolerance_pct, 50):  # 50 paise unit tolerance
                    price_gap = inv_price - po_price
                    total_price_impact = int(price_gap * inv_qty)
                    discrepancies.append({
                        "discrepancy_type": "UNIT_PRICE_MISMATCH",
                        "severity": "HIGH" if abs(price_gap) > 10000 else "MEDIUM",
                        "severity_score": 0.75,
                        "expected_value": f"{format_currency_inr(po_price)} / {inv_item.get('unit', 'unit')}",
                        "received_value": f"{format_currency_inr(inv_price)} / {inv_item.get('unit', 'unit')}",
                        "gap_paise": total_price_impact,
                        "affected_line_or_field": f"Line {idx+1}: {item_name} (Unit Price)",
                        "suggested_action": "Request updated invoice with contracted unit price"
                    })

                # Quantity mismatch
                if abs(inv_qty - po_qty) > 0.001:
                    qty_gap = inv_qty - po_qty
                    qty_impact_paise = int(qty_gap * po_price)
                    discrepancies.append({
                        "discrepancy_type": "QUANTITY_MISMATCH",
                        "severity": "HIGH" if abs(qty_gap) > 5 else "MEDIUM",
                        "severity_score": 0.70,
                        "expected_value": f"{po_qty} {matched_po_item.get('unit', 'units')}",
                        "received_value": f"{inv_qty} {inv_item.get('unit', 'units')}",
                        "gap_paise": qty_impact_paise,
                        "affected_line_or_field": f"Line {idx+1}: {item_name} (Quantity)",
                        "suggested_action": "Verify goods receipt note (GRN) or request credit note for billed quantity"
                    })

    # ----------------------------------------------------
    # Rule 5: Duplicate Invoices
    # ----------------------------------------------------
    for other_inv in all_invoices:
        if other_inv.get("id") == invoice.get("id"):
            continue
        
        # Exact invoice number and vendor match
        is_same_number = (
            other_inv.get("invoice_number", "").strip().upper() == inv_num.strip().upper()
            and other_inv.get("vendor_normalized", "") == inv_vendor
        )
        
        # Or exact vendor + exact amount + close date (potential duplicate submission with typo in invoice number)
        is_same_amount_and_date = False
        if other_inv.get("vendor_normalized", "") == inv_vendor and other_inv.get("total_amount_paise") == inv_total:
            d1 = invoice.get("invoice_date", "")[:10]
            d2 = other_inv.get("invoice_date", "")[:10]
            if d1 and d2 and d1 == d2:
                is_same_amount_and_date = True

        if is_same_number or is_same_amount_and_date:
            dup_id = other_inv.get("invoice_number", "INV-DUP")
            discrepancies.append({
                "discrepancy_type": "DUPLICATE_INVOICE",
                "severity": "CRITICAL",
                "severity_score": 0.98,
                "expected_value": "Single unique invoice",
                "received_value": f"Duplicate of existing invoice {dup_id}",
                "gap_paise": inv_total,
                "affected_line_or_field": "Invoice Number & Vendor",
                "suggested_action": "Reject invoice immediately to prevent double payment"
            })
            break  # Flag once

    # ----------------------------------------------------
    # Rule 6: Tax Calculation Errors (GST rates: 5, 12, 18, 28)
    # ----------------------------------------------------
    calc_tax_paise = 0
    declared_tax_paise = invoice.get("tax_total_paise", 0)
    declared_subtotal_paise = invoice.get("subtotal_paise", 0)
    has_tax_rate_error = False

    for idx, item in enumerate(invoice.get("line_items", [])):
        rate = float(item.get("tax_rate_percent", 18.0))
        item_amt = int(item.get("amount_paise", 0))
        
        # Check if rate is in allowed standard GST brackets (or 0% exempt)
        if int(rate) not in gst_rates and rate != 0.0:
            has_tax_rate_error = True
            discrepancies.append({
                "discrepancy_type": "TAX_CALCULATION_ERROR",
                "severity": "HIGH",
                "severity_score": 0.80,
                "expected_value": f"GST rate in {gst_rates}%",
                "received_value": f"Applied GST rate: {rate}%",
                "gap_paise": 0,
                "affected_line_or_field": f"Line {idx+1}: {item.get('item_name')} GST Rate",
                "suggested_action": "Request revised invoice with standard statutory GST slab"
            })
        
        calc_tax_paise += int(round(item_amt * (rate / 100.0)))

    # Also check aggregate tax math if subtotal and tax total were provided
    if not has_tax_rate_error and declared_tax_paise > 0 and calc_tax_paise > 0:
        if not is_within_tolerance(calc_tax_paise, declared_tax_paise, tolerance_pct, min_tolerance_paise):
            tax_gap = declared_tax_paise - calc_tax_paise
            discrepancies.append({
                "discrepancy_type": "TAX_CALCULATION_ERROR",
                "severity": "MEDIUM",
                "severity_score": 0.65,
                "expected_value": format_currency_inr(calc_tax_paise),
                "received_value": format_currency_inr(declared_tax_paise),
                "gap_paise": tax_gap,
                "affected_line_or_field": "Total Tax Calculation",
                "suggested_action": "Hold payment and request corrected invoice recalculating GST total"
            })

    # ----------------------------------------------------
    # Rule 7 & 8: Payment Reconciliation (Overpayment & Missing/Partial Payment past due date)
    # ----------------------------------------------------
    total_paid_paise = sum(p.get("amount_paid_paise", 0) for p in linked_payments)
    
    if linked_payments:
        # Overpayment check
        if total_paid_paise > inv_total and not is_within_tolerance(inv_total, total_paid_paise, tolerance_pct, min_tolerance_paise):
            overpay_gap = total_paid_paise - inv_total
            discrepancies.append({
                "discrepancy_type": "OVERPAYMENT",
                "severity": "CRITICAL",
                "severity_score": 0.92,
                "expected_value": format_currency_inr(inv_total),
                "received_value": format_currency_inr(total_paid_paise),
                "gap_paise": overpay_gap,
                "affected_line_or_field": "Payment Disbursements",
                "suggested_action": "Contact vendor immediately for debit note or credit offset against future invoices"
            })
    
    # Missing or partial payment past due date
    due_date_str = invoice.get("due_date")
    if due_date_str:
        try:
            due_dt = datetime.strptime(due_date_str[:10], "%Y-%m-%d")
            # If past due date and underpaid beyond tolerance
            if datetime.now() > due_dt:
                if total_paid_paise < inv_total and not is_within_tolerance(inv_total, total_paid_paise, tolerance_pct, min_tolerance_paise):
                    shortfall = inv_total - total_paid_paise
                    discrepancies.append({
                        "discrepancy_type": "MISSING_OR_PARTIAL_PAYMENT",
                        "severity": "MEDIUM",
                        "severity_score": 0.60,
                        "expected_value": format_currency_inr(inv_total),
                        "received_value": format_currency_inr(total_paid_paise),
                        "gap_paise": shortfall,
                        "affected_line_or_field": f"Payment Status (Due: {due_date_str[:10]})",
                        "suggested_action": "Schedule balance payment to prevent vendor penalty or supply halt"
                    })
        except Exception:
            pass

    return discrepancies
