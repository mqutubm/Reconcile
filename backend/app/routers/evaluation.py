"""
Evaluation Benchmark Router.
Runs live synthetic evaluation reporting Precision, Recall, F1, Rules vs Rules+ML,
and executes hand-written tricky test cases in real-time.
Also provides sample demonstration data seeding.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
import json

from ..db.database import get_db
from ..db.models import PurchaseOrder, Invoice, Payment, AuditLog
from ..core.synthetic_data import generate_synthetic_benchmark, run_benchmark_evaluation, get_handwritten_tricky_cases
from ..core.normalizer import normalize_vendor
from ..schemas.reconciliation import EvaluationResultSchema

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.post("/run-benchmark", response_model=EvaluationResultSchema)
def execute_live_evaluation(
    n_samples: int = Query(300, ge=50, le=1000, description="Number of synthetic sets to evaluate")
):
    """
    Run the live evaluation benchmark over synthetic datasets with injected ground truth.
    Reports precision, recall, F1, rules vs rules+ML, and tricky edge cases.
    """
    dataset = generate_synthetic_benchmark(n_samples=n_samples)
    results = run_benchmark_evaluation(dataset)
    return results


@router.get("/tricky-cases")
def list_tricky_cases():
    """Run and return status of hand-written tricky edge cases."""
    cases = get_handwritten_tricky_cases()
    results = []
    for tc in cases:
        passed = tc["test_function"]()
        results.append({
            "case_id": tc["case_id"],
            "title": tc["title"],
            "description": tc["description"],
            "expected_behavior": tc["expected_behavior"],
            "status": "PASSED" if passed else "FAILED"
        })
    return results


@router.post("/seed-demo-data")
def seed_demo_data(db: Session = Depends(get_db)):
    """
    Seed realistic AP sample data directly reflecting the PDF specifications:
    - Example 1: PO of Rs. 50,000 vs Invoice of Rs. 52,000 (Rs. 2,000 4% freight charge gap)
    - Example 2: Vendor legal variant ('Sharma Steel Traders' vs 'SHARMA STEELTRADERS PVT. LTD.')
    - Example 3: Non-standard statutory GST rate (21% instead of 5, 12, 18, 28%)
    - Example 4: Duplicate invoice submission
    - Example 5: Clean matching invoice with exact PO and payment
    - Example 6: Overpayment disbursement
    - Example 7: Unmatched invoice with no PO
    - Example 8: Low-confidence scan needing pre-match extraction review
    """
    # Clear existing demo records
    db.query(Invoice).delete()
    db.query(PurchaseOrder).delete()
    db.query(Payment).delete()
    db.commit()

    # 1. PO-2026-0891 (Rs. 50,000 total)
    po1 = PurchaseOrder(
        po_number="PO-2026-0891",
        vendor_raw="Sharma Steel Traders",
        vendor_normalized=normalize_vendor("Sharma Steel Traders"),
        po_date="2026-04-10",
        subtotal_paise=4237288,
        tax_total_paise=762712,
        total_amount_paise=5000000,  # Rs. 50,000.00
        line_items_json=json.dumps([
            {
                "item_name": "TMT Rebars Grade 550D",
                "description": "12mm Structural Steel Rods",
                "quantity": 1000.0,
                "unit": "kg",
                "unit_price_paise": 4237,
                "tax_rate_percent": 18.0,
                "amount_paise": 4237288
            }
        ]),
        status="OPEN",
        confidence_score=1.0,
        file_source="PO_SharmaSteel_50000.pdf"
    )
    db.add(po1)

    # 1b. Matching Invoice INV-45012 with Rs. 52,000 (Rs. 2,000 freight gap)
    inv1 = Invoice(
        invoice_number="INV-45012",
        po_number_reference="PO-2026-0891",
        vendor_raw="SHARMA STEELTRADERS PVT. LTD.",
        vendor_normalized=normalize_vendor("SHARMA STEELTRADERS PVT. LTD."),
        invoice_date="2026-04-14",
        due_date="2026-05-14",
        subtotal_paise=4406780,
        tax_total_paise=793220,
        total_amount_paise=5200000,  # Rs. 52,000.00 (Rs. 2,000 mismatch!)
        line_items_json=json.dumps([
            {
                "item_name": "TMT Rebars Grade 550D",
                "description": "12mm Structural Steel Rods",
                "quantity": 1000.0,
                "unit": "kg",
                "unit_price_paise": 4237,
                "tax_rate_percent": 18.0,
                "amount_paise": 4237288
            },
            {
                "item_name": "Unapproved Freight & Handling",
                "description": "Express Transportation Surcharge",
                "quantity": 1.0,
                "unit": "trip",
                "unit_price_paise": 169492,
                "tax_rate_percent": 18.0,
                "amount_paise": 169492
            }
        ]),
        status="PENDING_MATCH",
        confidence_score=0.98,
        file_source="INV_45012_SharmaSteel.pdf"
    )
    db.add(inv1)

    # 2. Clean PO & Invoice: Titan Electricals (Rs. 1,18,000)
    po2 = PurchaseOrder(
        po_number="PO-2026-0902",
        vendor_raw="Titan Electricals Ltd",
        vendor_normalized=normalize_vendor("Titan Electricals Ltd"),
        po_date="2026-04-12",
        subtotal_paise=10000000,
        tax_total_paise=1800000,
        total_amount_paise=11800000,  # Rs. 1,18,000.00
        line_items_json=json.dumps([
            {
                "item_name": "Industrial Circuit Breakers 32A",
                "description": "Schneider Electric 32A Triple Pole",
                "quantity": 50.0,
                "unit": "pcs",
                "unit_price_paise": 200000,
                "tax_rate_percent": 18.0,
                "amount_paise": 10000000
            }
        ]),
        status="OPEN",
        confidence_score=1.0,
        file_source="PO_Titan_0902.pdf"
    )
    db.add(po2)

    inv2 = Invoice(
        invoice_number="INV-88192",
        po_number_reference="PO-2026-0902",
        vendor_raw="Titan Electricals Ltd",
        vendor_normalized=normalize_vendor("Titan Electricals Ltd"),
        invoice_date="2026-04-15",
        due_date="2026-05-15",
        subtotal_paise=10000000,
        tax_total_paise=1800000,
        total_amount_paise=11800000,  # Clean match!
        line_items_json=json.dumps([
            {
                "item_name": "Industrial Circuit Breakers 32A",
                "description": "Schneider Electric 32A Triple Pole",
                "quantity": 50.0,
                "unit": "pcs",
                "unit_price_paise": 200000,
                "tax_rate_percent": 18.0,
                "amount_paise": 10000000
            }
        ]),
        status="PENDING_MATCH",
        confidence_score=1.0,
        file_source="INV_88192_Titan.pdf"
    )
    db.add(inv2)

    pay2 = Payment(
        payment_reference="TXN-NEFT-88192",
        invoice_reference="INV-88192",
        vendor_raw="Titan Electricals Ltd",
        vendor_normalized=normalize_vendor("Titan Electricals Ltd"),
        payment_date="2026-05-10",
        amount_paid_paise=11800000,
        payment_method="NEFT"
    )
    db.add(pay2)

    # 3. Tax Calculation Error (Non-standard 21% GST): Bharat Chemicals
    po3 = PurchaseOrder(
        po_number="PO-2026-0915",
        vendor_raw="Bharat Chemicals & Reagents",
        vendor_normalized=normalize_vendor("Bharat Chemicals & Reagents"),
        po_date="2026-04-15",
        subtotal_paise=8000000,
        tax_total_paise=1440000,  # 18% = 14,400
        total_amount_paise=9440000,
        line_items_json=json.dumps([
            {
                "item_name": "Laboratory Grade Acetone",
                "description": "50L Drum Pure Reagent",
                "quantity": 10.0,
                "unit": "ltr",
                "unit_price_paise": 800000,
                "tax_rate_percent": 18.0,
                "amount_paise": 8000000
            }
        ]),
        file_source="PO_Bharat_0915.pdf"
    )
    db.add(po3)

    inv3 = Invoice(
        invoice_number="INV-BC-304",
        po_number_reference="PO-2026-0915",
        vendor_raw="Bharat Chemicals Corp",
        vendor_normalized=normalize_vendor("Bharat Chemicals Corp"),
        invoice_date="2026-04-18",
        due_date="2026-05-18",
        subtotal_paise=8000000,
        tax_total_paise=1680000,  # Non-standard 21% GST!
        total_amount_paise=9680000,
        line_items_json=json.dumps([
            {
                "item_name": "Laboratory Grade Acetone",
                "description": "50L Drum Pure Reagent",
                "quantity": 10.0,
                "unit": "ltr",
                "unit_price_paise": 800000,
                "tax_rate_percent": 21.0,  # ERROR!
                "amount_paise": 8000000
            }
        ]),
        status="PENDING_MATCH",
        confidence_score=0.96,
        file_source="INV_BC_304.pdf"
    )
    db.add(inv3)

    # 4. Duplicate Invoice: Greenline Packaging
    po4 = PurchaseOrder(
        po_number="PO-2026-0930",
        vendor_raw="Greenline Packaging Solutions",
        vendor_normalized=normalize_vendor("Greenline Packaging Solutions"),
        po_date="2026-04-20",
        subtotal_paise=3500000,
        tax_total_paise=420000,
        total_amount_paise=3920000,
        line_items_json=json.dumps([
            {
                "item_name": "Custom Shipping Boxes (3-Ply)",
                "description": "Eco Corrugated Cardboard",
                "quantity": 2500.0,
                "unit": "pcs",
                "unit_price_paise": 140,
                "tax_rate_percent": 12.0,
                "amount_paise": 3500000
            }
        ]),
        file_source="PO_Greenline_0930.pdf"
    )
    db.add(po4)

    inv4_a = Invoice(
        invoice_number="INV-GP-7701",
        po_number_reference="PO-2026-0930",
        vendor_raw="Greenline Packaging Solutions",
        vendor_normalized=normalize_vendor("Greenline Packaging Solutions"),
        invoice_date="2026-04-22",
        due_date="2026-05-22",
        subtotal_paise=3500000,
        tax_total_paise=420000,
        total_amount_paise=3920000,
        line_items_json=json.dumps([
            {
                "item_name": "Custom Shipping Boxes (3-Ply)",
                "description": "Eco Corrugated Cardboard",
                "quantity": 2500.0,
                "unit": "pcs",
                "unit_price_paise": 140,
                "tax_rate_percent": 12.0,
                "amount_paise": 3500000
            }
        ]),
        status="MATCHED",
        confidence_score=1.0,
        file_source="INV_GP_7701.pdf"
    )
    db.add(inv4_a)

    inv4_dup = Invoice(
        invoice_number="INV-GP-7701",  # Same invoice number!
        po_number_reference="PO-2026-0930",
        vendor_raw="Greenline Packaging Solutions",
        vendor_normalized=normalize_vendor("Greenline Packaging Solutions"),
        invoice_date="2026-04-24",
        due_date="2026-05-24",
        subtotal_paise=3500000,
        tax_total_paise=420000,
        total_amount_paise=3920000,
        line_items_json=json.dumps([
            {
                "item_name": "Custom Shipping Boxes (3-Ply)",
                "description": "Eco Corrugated Cardboard",
                "quantity": 2500.0,
                "unit": "pcs",
                "unit_price_paise": 140,
                "tax_rate_percent": 12.0,
                "amount_paise": 3500000
            }
        ]),
        status="PENDING_MATCH",
        confidence_score=0.99,
        file_source="INV_GP_7701_Resubmitted.pdf"
    )
    db.add(inv4_dup)

    # 5. Overpayment Case: Apex Logistics
    po5 = PurchaseOrder(
        po_number="PO-2026-0945",
        vendor_raw="Apex Logistics India",
        vendor_normalized=normalize_vendor("Apex Logistics India"),
        po_date="2026-04-22",
        subtotal_paise=6000000,
        tax_total_paise=1080000,
        total_amount_paise=7080000,
        line_items_json=json.dumps([
            {
                "item_name": "Interstate Freight Transport",
                "description": "Delhi to Mumbai Container Transport",
                "quantity": 2.0,
                "unit": "trip",
                "unit_price_paise": 3000000,
                "tax_rate_percent": 18.0,
                "amount_paise": 6000000
            }
        ]),
        file_source="PO_Apex_0945.pdf"
    )
    db.add(po5)

    inv5 = Invoice(
        invoice_number="INV-APX-109",
        po_number_reference="PO-2026-0945",
        vendor_raw="Apex Logistics India",
        vendor_normalized=normalize_vendor("Apex Logistics India"),
        invoice_date="2026-04-25",
        due_date="2026-05-25",
        subtotal_paise=6000000,
        tax_total_paise=1080000,
        total_amount_paise=7080000,  # ₹70,800
        line_items_json=json.dumps([
            {
                "item_name": "Interstate Freight Transport",
                "description": "Delhi to Mumbai Container Transport",
                "quantity": 2.0,
                "unit": "trip",
                "unit_price_paise": 3000000,
                "tax_rate_percent": 18.0,
                "amount_paise": 6000000
            }
        ]),
        status="PENDING_MATCH",
        file_source="INV_APX_109.pdf"
    )
    db.add(inv5)

    # Overpayment by ₹10,000 (total paid ₹80,800)
    pay5 = Payment(
        payment_reference="TXN-RTGS-55410",
        invoice_reference="INV-APX-109",
        vendor_raw="Apex Logistics India",
        vendor_normalized=normalize_vendor("Apex Logistics India"),
        payment_date="2026-05-02",
        amount_paid_paise=8080000,  # Overpayment!
        payment_method="RTGS"
    )
    db.add(pay5)

    # 6. Unmatched Invoice with no PO
    inv6 = Invoice(
        invoice_number="INV-UNLINKED-991",
        po_number_reference=None,  # No PO
        vendor_raw="Zenith Engineering Works",
        vendor_normalized=normalize_vendor("Zenith Engineering Works"),
        invoice_date="2026-04-28",
        due_date="2026-05-28",
        subtotal_paise=2500000,
        tax_total_paise=450000,
        total_amount_paise=2950000,
        line_items_json=json.dumps([
            {
                "item_name": "Emergency Machine Lathe Repair",
                "description": "Unscheduled maintenance labor",
                "quantity": 1.0,
                "unit": "job",
                "unit_price_paise": 2500000,
                "tax_rate_percent": 18.0,
                "amount_paise": 2500000
            }
        ]),
        status="PENDING_MATCH",
        file_source="INV_Zenith_Unlinked.pdf"
    )
    db.add(inv6)

    # 7. Low-confidence scanned document needing extraction review
    inv7 = Invoice(
        invoice_number="SCAN-INV-441",
        po_number_reference="PO-2026-0891",
        vendor_raw="Sharma Steel T...",
        vendor_normalized="Sharma Steel Traders",
        invoice_date="2026-05-02",
        due_date="2026-06-02",
        subtotal_paise=1250000,
        tax_total_paise=225000,
        total_amount_paise=1475000,
        line_items_json=json.dumps([
            {
                "item_name": "Welding Electrodes (E6013)",
                "description": "Mild Steel Welding Rods",
                "quantity": 5.0,
                "unit": "box",
                "unit_price_paise": 250000,
                "tax_rate_percent": 18.0,
                "amount_paise": 1250000
            }
        ]),
        confidence_score=0.68,  # Low confidence OCR!
        needs_extraction_review=True,
        file_source="Scanned_Receipt_0502.jpg"
    )
    db.add(inv7)

    # Audit log
    audit = AuditLog(
        action_type="DATABASE_SEEDED",
        target_type="SYSTEM",
        target_id="DEMO_DATASET",
        user_name="System Initializer",
        details="Populated demonstrative AP records reflecting real specifications (Freight mismatch, Legal vendor aliases, GST errors, Duplicates, Scans)."
    )
    db.add(audit)
    db.commit()

    return {
        "status": "success",
        "message": "Demo data populated with POs, Invoices, Payments, and edge cases.",
        "invoices_count": db.query(Invoice).count(),
        "purchase_orders_count": db.query(PurchaseOrder).count(),
        "payments_count": db.query(Payment).count()
    }
