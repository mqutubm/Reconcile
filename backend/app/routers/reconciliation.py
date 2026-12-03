"""
Three-Way Reconciliation & Human Review Endpoints.
Executes matching, rules, ML anomaly detection, grounded explanation generation,
and powers the human-in-the-loop review workflow.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..db.database import get_db
from ..db.models import PurchaseOrder, Invoice, Payment, Discrepancy, AuditLog, SystemSettings
from ..core.money import format_currency_inr
from ..core.matcher import match_invoice_to_po, match_payment_to_invoice
from ..core.rule_engine import evaluate_discrepancies
from ..core.ml_engine import anomaly_detector, calculate_severity_score
from ..core.explanation_engine import generate_explanation_with_verification
from ..schemas.reconciliation import DiscrepancySchema, ReviewActionRequest

router = APIRouter(prefix="/api/reconciliation", tags=["reconciliation"])


@router.post("/run")
def run_reconciliation(db: Session = Depends(get_db)):
    """
    Run 3-way matching and discrepancy evaluation on all pending invoices.
    """
    settings = db.query(SystemSettings).first()
    tol_pct = settings.tolerance_percentage if settings else 1.0
    min_paise = settings.min_tolerance_paise if settings else 1000
    gst_rates = settings.gst_allowed_rates if settings else [5, 12, 18, 28]

    invoices = db.query(Invoice).all()
    pos = db.query(PurchaseOrder).all()
    payments = db.query(Payment).all()

    # Prepare dictionaries for matching engines
    po_dicts = [{
        "id": p.id,
        "po_number": p.po_number,
        "vendor_normalized": p.vendor_normalized,
        "po_date": p.po_date,
        "total_amount_paise": p.total_amount_paise,
        "subtotal_paise": p.subtotal_paise,
        "tax_total_paise": p.tax_total_paise,
        "line_items": p.line_items
    } for p in pos]

    inv_dicts = [{
        "id": i.id,
        "invoice_number": i.invoice_number,
        "po_number_reference": i.po_number_reference,
        "vendor_raw": i.vendor_raw,
        "vendor_normalized": i.vendor_normalized,
        "invoice_date": i.invoice_date,
        "due_date": i.due_date,
        "total_amount_paise": i.total_amount_paise,
        "subtotal_paise": i.subtotal_paise,
        "tax_total_paise": i.tax_total_paise,
        "line_items": i.line_items
    } for i in invoices]

    pay_dicts = [{
        "id": py.id,
        "payment_reference": py.payment_reference,
        "invoice_reference": py.invoice_reference,
        "vendor_normalized": py.vendor_normalized,
        "payment_date": py.payment_date,
        "amount_paid_paise": py.amount_paid_paise,
        "payment_method": py.payment_method
    } for py in payments]

    # Fit ML baseline on current dataset
    anomaly_detector.fit_baseline(inv_dicts)

    # Clear previous pending discrepancies to avoid stale duplicate entries
    db.query(Discrepancy).filter(Discrepancy.status == "PENDING_REVIEW").delete()

    created_cases = []

    # Map payments to invoices
    payment_map = {}
    for pay_dict in pay_dicts:
        matched_inv, method, score = match_payment_to_invoice(pay_dict, inv_dicts, tol_pct, min_paise)
        if matched_inv:
            payment_map.setdefault(matched_inv["id"], []).append(pay_dict)
            # Update DB payment record
            db_pay = db.query(Payment).filter(Payment.id == pay_dict["id"]).first()
            if db_pay:
                db_pay.matched_invoice_id = matched_inv["id"]

    case_counter = 1000

    for inv_dict in inv_dicts:
        inv_id = inv_dict["id"]
        db_inv = db.query(Invoice).filter(Invoice.id == inv_id).first()

        # Step 1: 3-way Matching (Invoice to PO)
        matched_po, po_match_method, po_match_score = match_invoice_to_po(inv_dict, po_dicts, tol_pct, min_paise)
        if matched_po and db_inv:
            db_inv.matched_po_id = matched_po["id"]

        linked_pays = payment_map.get(inv_id, [])

        # Step 2: Deterministic Rule Engine
        detected = evaluate_discrepancies(
            invoice=inv_dict,
            matched_po=matched_po,
            linked_payments=linked_pays,
            all_invoices=inv_dicts,
            tolerance_pct=tol_pct,
            min_tolerance_paise=min_paise,
            gst_allowed_rates=gst_rates
        )

        # Step 3: ML Anomaly Detector (Isolation Forest)
        if settings and settings.enable_ml_anomaly:
            ml_anomaly = anomaly_detector.detect_anomaly(inv_dict, matched_po)
            if ml_anomaly:
                # Add anomaly if not already covered by simple amount rule
                has_amt_rule = any(d["discrepancy_type"] == "AMOUNT_MISMATCH" for d in detected)
                if not has_amt_rule:
                    detected.append(ml_anomaly)

        # Step 4: Explanation Generation & Severity Prioritization
        if detected:
            if db_inv:
                db_inv.status = "DISCREPANCY"
            
            for item in detected:
                case_counter += 1
                case_id = f"CASE-{datetime.utcnow().year}-{case_counter}"

                po_total = matched_po["total_amount_paise"] if matched_po else 0
                sev_info = calculate_severity_score(
                    discrepancy_type=item["discrepancy_type"],
                    gap_paise=item.get("gap_paise", 0),
                    po_total_paise=po_total
                )

                # Grounding-checked explanation
                explanation, source = generate_explanation_with_verification(
                    discrepancy=item,
                    invoice=inv_dict,
                    po=matched_po,
                    payment=linked_pays[0] if linked_pays else None
                )

                discrepancy_entry = Discrepancy(
                    case_id=case_id,
                    invoice_id=inv_id,
                    po_id=matched_po["id"] if matched_po else None,
                    payment_id=linked_pays[0]["id"] if linked_pays else None,
                    discrepancy_type=item["discrepancy_type"],
                    severity=sev_info["severity"],
                    severity_score=sev_info["severity_score"],
                    expected_value=str(item["expected_value"]),
                    received_value=str(item["received_value"]),
                    gap_paise=item.get("gap_paise", 0),
                    affected_line_or_field=item.get("affected_line_or_field", "General"),
                    ai_explanation=explanation,
                    explanation_source=source,
                    suggested_action=item.get("suggested_action", "Review and confirm with vendor"),
                    status="PENDING_REVIEW"
                )
                db.add(discrepancy_entry)
                created_cases.append(case_id)
        else:
            if db_inv:
                db_inv.status = "MATCHED"

    # Log audit
    audit = AuditLog(
        action_type="MATCH_PERFORMED",
        target_type="RECONCILIATION_RUN",
        target_id=f"RUN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        user_name="AutoReconcile Engine",
        details=f"Evaluated {len(inv_dicts)} invoices. Found {len(created_cases)} discrepancies requiring human review."
    )
    db.add(audit)
    db.commit()

    return {
        "status": "success",
        "invoices_evaluated": len(inv_dicts),
        "discrepancies_found": len(created_cases),
        "case_ids": created_cases
    }


@router.get("/discrepancies")
def list_discrepancies(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    discrepancy_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    List discrepancies sorted by severity score DESC (highest risk first).
    """
    query = db.query(Discrepancy)
    if status:
        query = query.filter(Discrepancy.status == status)
    if severity:
        query = query.filter(Discrepancy.severity == severity)
    if discrepancy_type:
        query = query.filter(Discrepancy.discrepancy_type == discrepancy_type)

    # Crucial: most important cases appear first
    records = query.order_by(Discrepancy.severity_score.desc(), Discrepancy.id.desc()).all()

    output = []
    for d in records:
        inv = d.invoice
        po = d.po
        pay = d.payment

        output.append({
            "id": d.id,
            "case_id": d.case_id,
            "invoice_id": d.invoice_id,
            "po_id": d.po_id,
            "payment_id": d.payment_id,
            "discrepancy_type": d.discrepancy_type,
            "severity": d.severity,
            "severity_score": d.severity_score,
            "expected_value": d.expected_value,
            "received_value": d.received_value,
            "gap_paise": d.gap_paise,
            "gap_formatted": format_currency_inr(d.gap_paise),
            "affected_line_or_field": d.affected_line_or_field,
            "ai_explanation": d.ai_explanation,
            "explanation_source": d.explanation_source,
            "suggested_action": d.suggested_action,
            "status": d.status,
            "reviewer_decision": d.reviewer_decision,
            "reviewer_notes": d.reviewer_notes,
            "reviewer_name": d.reviewer_name,
            "decided_at": d.decided_at,
            "created_at": d.created_at,
            "invoice_summary": {
                "invoice_number": inv.invoice_number if inv else "N/A",
                "vendor_normalized": inv.vendor_normalized if inv else "N/A",
                "total_formatted": format_currency_inr(inv.total_amount_paise) if inv else "₹0.00"
            },
            "po_summary": {
                "po_number": po.po_number if po else "No PO",
                "total_formatted": format_currency_inr(po.total_amount_paise) if po else "N/A"
            } if po else None
        })

    return output


@router.get("/discrepancies/{discrepancy_id}/side-by-side")
def get_side_by_side_comparison(
    discrepancy_id: int,
    db: Session = Depends(get_db)
):
    """
    Detailed side-by-side view for human reviewer:
    Presents PO, Invoice, and Payment records with highlighted differences.
    """
    d = db.query(Discrepancy).filter(Discrepancy.id == discrepancy_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Discrepancy record not found")

    inv = d.invoice
    po = d.po
    pay = d.payment

    # Formatted details
    inv_details = None
    if inv:
        inv_details = {
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "vendor_raw": inv.vendor_raw,
            "vendor_normalized": inv.vendor_normalized,
            "invoice_date": inv.invoice_date,
            "due_date": inv.due_date,
            "subtotal_paise": inv.subtotal_paise,
            "subtotal_formatted": format_currency_inr(inv.subtotal_paise),
            "tax_total_paise": inv.tax_total_paise,
            "tax_total_formatted": format_currency_inr(inv.tax_total_paise),
            "total_amount_paise": inv.total_amount_paise,
            "total_amount_formatted": format_currency_inr(inv.total_amount_paise),
            "line_items": [
                {
                    **item,
                    "unit_price_formatted": format_currency_inr(item.get("unit_price_paise", 0)),
                    "amount_formatted": format_currency_inr(item.get("amount_paise", 0))
                } for item in inv.line_items
            ],
            "file_source": inv.file_source
        }

    po_details = None
    if po:
        po_details = {
            "id": po.id,
            "po_number": po.po_number,
            "vendor_raw": po.vendor_raw,
            "vendor_normalized": po.vendor_normalized,
            "po_date": po.po_date,
            "subtotal_paise": po.subtotal_paise,
            "subtotal_formatted": format_currency_inr(po.subtotal_paise),
            "tax_total_paise": po.tax_total_paise,
            "tax_total_formatted": format_currency_inr(po.tax_total_paise),
            "total_amount_paise": po.total_amount_paise,
            "total_amount_formatted": format_currency_inr(po.total_amount_paise),
            "line_items": [
                {
                    **item,
                    "unit_price_formatted": format_currency_inr(item.get("unit_price_paise", 0)),
                    "amount_formatted": format_currency_inr(item.get("amount_paise", 0))
                } for item in po.line_items
            ],
            "file_source": po.file_source
        }

    pay_details = None
    if pay:
        pay_details = {
            "id": pay.id,
            "payment_reference": pay.payment_reference,
            "invoice_reference": pay.invoice_reference,
            "vendor_raw": pay.vendor_raw,
            "payment_date": pay.payment_date,
            "amount_paid_paise": pay.amount_paid_paise,
            "amount_paid_formatted": format_currency_inr(pay.amount_paid_paise),
            "payment_method": pay.payment_method
        }

    return {
        "discrepancy": {
            "id": d.id,
            "case_id": d.case_id,
            "discrepancy_type": d.discrepancy_type,
            "severity": d.severity,
            "severity_score": d.severity_score,
            "expected_value": d.expected_value,
            "received_value": d.received_value,
            "gap_paise": d.gap_paise,
            "gap_formatted": format_currency_inr(d.gap_paise),
            "affected_line_or_field": d.affected_line_or_field,
            "ai_explanation": d.ai_explanation,
            "explanation_source": d.explanation_source,
            "suggested_action": d.suggested_action,
            "status": d.status,
            "reviewer_decision": d.reviewer_decision,
            "reviewer_notes": d.reviewer_notes,
            "reviewer_name": d.reviewer_name
        },
        "invoice": inv_details,
        "purchase_order": po_details,
        "payment": pay_details
    }


@router.post("/discrepancies/{discrepancy_id}/decision")
def make_reviewer_decision(
    discrepancy_id: int,
    decision_req: ReviewActionRequest,
    db: Session = Depends(get_db)
):
    """
    Human-in-the-loop decision:
    Reviewer approves, rejects, or escalates the suggested action.
    Every decision is logged permanently to the audit trail.
    """
    action = decision_req.action.upper()
    if action not in ["APPROVE", "REJECT", "ESCALATE"]:
        raise HTTPException(status_code=400, detail="Action must be APPROVE, REJECT, or ESCALATE")

    d = db.query(Discrepancy).filter(Discrepancy.id == discrepancy_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Discrepancy not found")

    old_status = d.status
    if action == "APPROVE":
        d.status = "APPROVED"
        d.reviewer_decision = "APPROVE_SUGGESTED_ACTION"
    elif action == "REJECT":
        d.status = "REJECTED"
        d.reviewer_decision = "REJECT_SUGGESTED_ACTION"
    elif action == "ESCALATE":
        d.status = "ESCALATED"
        d.reviewer_decision = "ESCALATE_TO_FINANCE_MANAGER"

    d.reviewer_name = decision_req.reviewer_name
    d.reviewer_notes = decision_req.notes
    d.decided_at = datetime.utcnow()

    # Update parent invoice status
    if d.invoice:
        if action == "APPROVE":
            d.invoice.status = "APPROVED"
        elif action == "REJECT":
            d.invoice.status = "REJECTED"
        elif action == "ESCALATE":
            d.invoice.status = "ESCALATED"

    # Log to permanent audit trail
    audit = AuditLog(
        action_type=f"CASE_{action}",
        target_type="DISCREPANCY",
        target_id=d.case_id,
        user_name=decision_req.reviewer_name,
        details=f"Status changed from {old_status} to {d.status}. Suggested Action: '{d.suggested_action}'. Reviewer Notes: '{decision_req.notes}'"
    )
    db.add(audit)
    db.commit()

    return {
        "status": "success",
        "case_id": d.case_id,
        "new_status": d.status,
        "reviewer": d.reviewer_name,
        "decided_at": d.decided_at
    }
