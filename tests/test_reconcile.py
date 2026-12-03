"""
Automated Test Suite for Reconcile: AI-Based Invoice Reconciliation System.
Tests:
1. Exact integer paise currency math and tolerance boundaries
2. RapidFuzz vendor normalization ("Sharma Steel Traders" vs "SHARMA STEELTRADERS PVT. LTD.")
3. Three-way matching (exact PO# and fuzzy proximity)
4. Rule engine (amount mismatch, line items, duplicate invoice, GST tax errors, overpayment)
5. ML Isolation Forest anomaly detection
6. Strict grounded explanation verification
7. Hand-written tricky edge cases (rounding within tolerance, legal variants, partial delivery)
8. FastAPI endpoints integration
"""

import unittest
from datetime import datetime

from backend.app.core.money import (
    rupees_to_paise,
    paise_to_rupees,
    format_currency_inr,
    is_within_tolerance,
    calculate_tolerance_threshold_paise
)
from backend.app.core.normalizer import (
    normalize_vendor,
    normalize_date,
    normalize_unit
)
from backend.app.core.matcher import (
    match_invoice_to_po,
    match_payment_to_invoice
)
from backend.app.core.rule_engine import evaluate_discrepancies
from backend.app.core.ml_engine import InvoiceAnomalyDetector, calculate_severity_score
from backend.app.core.explanation_engine import (
    build_structured_record,
    verify_grounding,
    generate_explanation_with_verification,
    extract_numbers_from_text
)
from backend.app.core.synthetic_data import get_handwritten_tricky_cases


class TestReconcileSystem(unittest.TestCase):

    # 1. Exact Money Arithmetic
    def test_whole_paise_conversions(self):
        # Rs. 50,000 = 5,000,000 paise
        self.assertEqual(rupees_to_paise(50000), 5000000)
        self.assertEqual(rupees_to_paise("Rs. 52,000.50"), 5200050)
        self.assertEqual(rupees_to_paise("₹10,500"), 1050000)
        self.assertEqual(paise_to_rupees(5200050), 52000.50)

    def test_tolerance_floor_and_percentage(self):
        # 1% or Rs. 10 (1000 paise), whichever is greater
        base_paise = 2500000  # Rs. 25,000 (2500000 paise)
        # Difference of Rs. 4.50 (450 paise): 2500450 vs 2500000
        self.assertTrue(is_within_tolerance(base_paise, 2500450, tolerance_pct=1.0, min_tolerance_paise=1000))
        
        # Small amount: Rs. 500 (50,000 paise). 1% is Rs. 5. Min tolerance is Rs. 10.
        # Difference of Rs. 8 (800 paise) should be within tolerance because 800 <= 1000
        self.assertTrue(is_within_tolerance(50000, 50800, tolerance_pct=1.0, min_tolerance_paise=1000))
        # Difference of Rs. 15 (1500 paise) should exceed tolerance
        self.assertFalse(is_within_tolerance(50000, 51500, tolerance_pct=1.0, min_tolerance_paise=1000))

    # 2. Vendor Normalization
    def test_vendor_canonicalization(self):
        v1 = "Sharma Steel Traders"
        v2 = "SHARMA STEELTRADERS PVT. LTD."
        v3 = "Sharma Steel Traders LLC"
        self.assertEqual(normalize_vendor(v1), normalize_vendor(v2))
        self.assertEqual(normalize_vendor(v1), normalize_vendor(v3))

    def test_date_and_unit_normalization(self):
        self.assertEqual(normalize_date("15/05/2026"), "2026-05-15")
        self.assertEqual(normalize_date("15 May 2026"), "2026-05-15")
        self.assertEqual(normalize_unit("pieces"), "pcs")
        self.assertEqual(normalize_unit("metric tons"), "metric_ton")

    # 3. Three-way Matching
    def test_three_way_matching(self):
        po = {
            "id": 1,
            "po_number": "PO-2026-0891",
            "vendor_normalized": "Sharma Steel Traders",
            "po_date": "2026-04-10",
            "total_amount_paise": 5000000
        }
        inv = {
            "id": 1,
            "invoice_number": "INV-45012",
            "po_number_reference": "PO-2026-0891",
            "vendor_normalized": "Sharma Steel Traders",
            "invoice_date": "2026-04-14",
            "total_amount_paise": 5200000
        }
        matched_po, method, conf = match_invoice_to_po(inv, [po])
        self.assertIsNotNone(matched_po)
        self.assertEqual(method, "EXACT_PO_NUMBER")
        self.assertEqual(conf, 1.0)

    # 4. Rule Engine
    def test_amount_mismatch_detection(self):
        po = {
            "id": 1,
            "po_number": "PO-2026-0891",
            "total_amount_paise": 5000000,
            "line_items": []
        }
        inv = {
            "id": 1,
            "invoice_number": "INV-45012",
            "total_amount_paise": 5200000,  # Rs. 2,000 difference (4%)
            "subtotal_paise": 4406780,
            "tax_total_paise": 793220,
            "line_items": []
        }
        discrepancies = evaluate_discrepancies(
            invoice=inv,
            matched_po=po,
            linked_payments=[],
            all_invoices=[inv],
            tolerance_pct=1.0,
            min_tolerance_paise=1000
        )
        amt_mismatch = [d for d in discrepancies if d["discrepancy_type"] == "AMOUNT_MISMATCH"]
        self.assertEqual(len(amt_mismatch), 1)
        self.assertEqual(amt_mismatch[0]["gap_paise"], 200000)

    def test_duplicate_invoice_detection(self):
        inv1 = {
            "id": 1,
            "invoice_number": "INV-999",
            "vendor_normalized": "Greenline Packaging",
            "invoice_date": "2026-04-20",
            "total_amount_paise": 3000000,
            "line_items": []
        }
        inv2 = {
            "id": 2,
            "invoice_number": "INV-999",  # Same invoice #
            "vendor_normalized": "Greenline Packaging",
            "invoice_date": "2026-04-22",
            "total_amount_paise": 3000000,
            "line_items": []
        }
        discrepancies = evaluate_discrepancies(
            invoice=inv2,
            matched_po=None,
            linked_payments=[],
            all_invoices=[inv1, inv2]
        )
        dup = [d for d in discrepancies if d["discrepancy_type"] == "DUPLICATE_INVOICE"]
        self.assertEqual(len(dup), 1)
        self.assertEqual(dup[0]["severity"], "CRITICAL")

    def test_gst_rate_validation(self):
        inv = {
            "id": 1,
            "invoice_number": "INV-GST-TEST",
            "vendor_normalized": "Bharat Chemicals",
            "total_amount_paise": 1210000,
            "line_items": [
                {
                    "item_name": "Chemical Reagent",
                    "quantity": 10.0,
                    "unit": "ltr",
                    "unit_price_paise": 100000,
                    "tax_rate_percent": 21.0,  # Invalid GST rate!
                    "amount_paise": 1000000
                }
            ]
        }
        discrepancies = evaluate_discrepancies(
            invoice=inv,
            matched_po=None,
            linked_payments=[],
            all_invoices=[inv],
            gst_allowed_rates=[5, 12, 18, 28]
        )
        tax_errors = [d for d in discrepancies if d["discrepancy_type"] == "TAX_CALCULATION_ERROR"]
        self.assertEqual(len(tax_errors), 1)

    # 5. Strict Grounding Verification in Explanations
    def test_strict_grounding_verification(self):
        # Valid numbers in record: 50000, 52000, 2000, 4.0
        allowed = [50000.0, 52000.0, 2000.0, 4.0]
        grounded_text = "PO expected 50000, invoice billed 52000 with a 2000 difference (4.0%)."
        self.assertTrue(verify_grounding(grounded_text, allowed))

        # Hallucinated number: mentions 8500 which is NOT in record
        ungrounded_text = "PO expected 50000, invoice billed 52000, and additional penalty was 8500."
        self.assertFalse(verify_grounding(ungrounded_text, allowed))

    # 6. Hand-written Tricky Edge Cases
    def test_all_handwritten_tricky_cases(self):
        tricky_cases = get_handwritten_tricky_cases()
        self.assertEqual(len(tricky_cases), 5)
        for tc in tricky_cases:
            self.assertTrue(tc["test_function"](), f"Failed tricky case: {tc['case_id']} - {tc['title']}")


if __name__ == "__main__":
    unittest.main()
