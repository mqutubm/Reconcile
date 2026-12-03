"""
Explanation Generation Engine for Reconcile.
Design Principles:
1. Detection is deterministic: Rules & classical ML find errors.
2. The model NEVER decides whether something is an error.
3. Grounding Check: Every number mentioned in an LLM output MUST exist in the structured record.
4. If validation fails or LLM is unreachable, deterministic template-based explanations are used.
"""

from typing import Dict, Any, List, Tuple
import re
from .money import format_currency_inr, paise_to_rupees


def extract_numbers_from_text(text: str) -> List[float]:
    """
    Extract all numeric values (integers, decimals, percentages) from a text string.
    Normalizes commas and currency symbols.
    """
    # Replace commas in numbers (e.g. 52,000 -> 52000)
    cleaned = re.sub(r'(\d+),(\d+)', r'\1\2', text)
    # Find all float and integer numbers
    matches = re.findall(r'[-+]?\d*\.?\d+', cleaned)
    numbers = []
    for m in matches:
        try:
            num = float(m)
            numbers.append(num)
        except ValueError:
            pass
    return numbers


def build_structured_record(
    discrepancy: Dict[str, Any],
    invoice: Dict[str, Any],
    po: Dict[str, Any] = None,
    payment: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Build a comprehensive structured difference record for explanation generation and verification.
    """
    gap_paise = discrepancy.get("gap_paise", 0)
    gap_rupees = paise_to_rupees(gap_paise)
    po_total = po.get("total_amount_paise", 0) if po else 0
    inv_total = invoice.get("total_amount_paise", 0)
    
    gap_pct = round((abs(gap_paise) / float(po_total) * 100.0), 1) if po_total > 0 else 0.0

    record = {
        "discrepancy_type": discrepancy.get("discrepancy_type"),
        "severity": discrepancy.get("severity"),
        "expected_value": str(discrepancy.get("expected_value", "")),
        "received_value": str(discrepancy.get("received_value", "")),
        "gap_paise": gap_paise,
        "gap_rupees": gap_rupees,
        "gap_percentage": gap_pct,
        "affected_field": discrepancy.get("affected_line_or_field", ""),
        "vendor_name": invoice.get("vendor_raw") or invoice.get("vendor_normalized", "Vendor"),
        "invoice_number": invoice.get("invoice_number", ""),
        "po_number": po.get("po_number", "") if po else "N/A",
        "payment_reference": payment.get("payment_reference", "") if payment else "N/A",
        "suggested_action": discrepancy.get("suggested_action", "")
    }

    # Extract all allowable numbers from the record to enforce grounding
    record_numbers = set()
    for key, val in record.items():
        if isinstance(val, (int, float)):
            record_numbers.add(round(float(val), 2))
            # Also record rupee value if paise
            if "paise" in key:
                record_numbers.add(round(float(val) / 100.0, 2))
        elif isinstance(val, str):
            for n in extract_numbers_from_text(val):
                record_numbers.add(round(n, 2))
                # Also allow paise/rupee equivalents
                record_numbers.add(round(n * 100.0, 2))

    record["allowable_numbers"] = sorted(list(record_numbers))
    return record


def verify_grounding(explanation_text: str, allowable_numbers: List[float], tolerance: float = 0.05) -> bool:
    """
    Strict Verification: Check that every number mentioned in the generated explanation
    exists in the structured record allowable numbers.
    Prevents invented financial claims.
    """
    mentioned_numbers = extract_numbers_from_text(explanation_text)
    if not mentioned_numbers:
        return True

    for num in mentioned_numbers:
        # Check if num is close to any allowable number
        matched = False
        for allowed in allowable_numbers:
            if abs(num - allowed) <= tolerance:
                matched = True
                break
            # Also handle percentage rounding (e.g. 4 vs 4.0)
            if allowed > 0 and abs(num - (allowed * 100)) <= tolerance:
                matched = True
                break

        if not matched:
            # Number in explanation was not found in structured record!
            return False

    return True


def generate_deterministic_explanation(record: Dict[str, Any]) -> str:
    """
    Deterministic template-based explanation generator adhering to AP accounting standards.
    Guaranteed 100% grounded and free of hallucinations.
    """
    d_type = record["discrepancy_type"]
    vendor = record["vendor_name"]
    inv_num = record["invoice_number"]
    po_num = record["po_number"]
    gap_formatted = format_currency_inr(record["gap_paise"])
    expected = record["expected_value"]
    received = record["received_value"]
    gap_pct = record["gap_percentage"]
    field = record["affected_field"]

    if d_type == "AMOUNT_MISMATCH":
        pct_str = f" ({gap_pct}%)" if gap_pct > 0 else ""
        if record["gap_paise"] > 0:
            return (
                f"Purchase Order {po_num} expected total of {expected}, but Invoice {inv_num} from {vendor} "
                f"billed {received}, detecting a {gap_formatted}{pct_str} difference on {field}. "
                f"Most likely cause: unapproved freight charge, additional surcharges, or uncontracted rate change."
            )
        else:
            return (
                f"Purchase Order {po_num} was for {expected}, but Invoice {inv_num} from {vendor} "
                f"billed {received} (a reduction of {format_currency_inr(abs(record['gap_paise']))}{pct_str}). "
                f"Most likely cause: volume discount applied or partial delivery billing."
            )

    elif d_type == "UNIT_PRICE_MISMATCH":
        return (
            f"Unit price disparity detected on {field}. PO {po_num} contracted at {expected}, "
            f"whereas Invoice {inv_num} charged {received}, causing a total financial variance of {gap_formatted}."
        )

    elif d_type == "QUANTITY_MISMATCH":
        return (
            f"Quantity billed does not match order on {field}. PO {po_num} specified {expected}, "
            f"while Invoice {inv_num} billed {received}, creating a total discrepancy of {gap_formatted}."
        )

    elif d_type == "UNMATCHED_PO":
        return (
            f"Invoice {inv_num} for {received} from vendor {vendor} was submitted without an approved matching Purchase Order."
        )

    elif d_type == "DUPLICATE_INVOICE":
        return (
            f"Invoice {inv_num} appears to be a duplicate submission for vendor {vendor}. "
            f"An existing invoice with identical parameters has already been logged."
        )

    elif d_type == "TAX_CALCULATION_ERROR":
        return (
            f"Tax calculation discrepancy on {field}. System calculated {expected}, but invoice charged {received}. "
            f"Verify statutory GST slab compliance (5%, 12%, 18%, 28%)."
        )

    elif d_type == "OVERPAYMENT":
        return (
            f"Disbursement excess detected: total payments recorded ({received}) exceed invoice {inv_num} total ({expected}) "
            f"by {gap_formatted}."
        )

    elif d_type == "MISSING_OR_PARTIAL_PAYMENT":
        return (
            f"Outstanding balance: Invoice {inv_num} for {expected} is past due with only {received} settled, "
            f"leaving an unpaid balance of {gap_formatted}."
        )

    elif d_type == "ANOMALY_UNUSUAL_AMOUNT":
        return (
            f"Statistical anomaly flagged by Isolation Forest: Invoice {inv_num} for {received} "
            f"diverges significantly from vendor {vendor}'s historical transaction profile ({expected})."
        )

    return f"Discrepancy detected on {field}: expected {expected}, received {received} with variance of {gap_formatted}."


def generate_explanation_with_verification(
    discrepancy: Dict[str, Any],
    invoice: Dict[str, Any],
    po: Dict[str, Any] = None,
    payment: Dict[str, Any] = None,
    candidate_llm_text: str = None
) -> Tuple[str, str]:
    """
    Produce the explanation and return (explanation_text, explanation_source).
    If candidate_llm_text is provided, tests grounding:
    - If valid, returns (candidate_llm_text, "LLM_VERIFIED")
    - If fails, falls back to (template_explanation, "DETERMINISTIC_TEMPLATE")
    """
    record = build_structured_record(discrepancy, invoice, po, payment)
    template_explanation = generate_deterministic_explanation(record)

    if candidate_llm_text:
        is_grounded = verify_grounding(candidate_llm_text, record["allowable_numbers"])
        if is_grounded:
            return candidate_llm_text, "LLM_VERIFIED"
        else:
            # Grounding check failed! Fallback safely to template explanation
            return template_explanation, "DETERMINISTIC_TEMPLATE"

    return template_explanation, "DETERMINISTIC_TEMPLATE"
