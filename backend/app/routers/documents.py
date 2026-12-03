"""
Document Ingestion & Extraction Review Endpoints.
Handles upload of POs, Invoices, and Payments via PDF, CSV, or direct JSON.
Enables human correction of low-confidence extractions before matching.
"""

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
import json

from ..db.database import get_db
from ..db.models import PurchaseOrder, Invoice, Payment, AuditLog
from ..core.extractor import extract_document
from ..core.money import rupees_to_paise, format_currency_inr
from ..core.normalizer import normalize_vendor, normalize_date
from ..schemas.reconciliation import POSchema, InvoiceSchema, PaymentSchema, ExtractionCorrectionRequest

router = APIRouter(prefix="/api/documents", tags=["documents"])

UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form("INVOICE"),  # INVOICE, PO, PAYMENT
    db: Session = Depends(get_db)
):
    """
    Upload a PDF, CSV, or image document. Extracts fields and saves records.
    """
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    extracted_result = extract_document(file_path)
    created_items = []

    if extracted_result["type"] == "csv":
        records = extracted_result["records"]
        for row in records:
            if doc_type == "PO":
                po = PurchaseOrder(
                    po_number=row["number"],
                    vendor_raw=row["vendor_raw"],
                    vendor_normalized=row["vendor_normalized"],
                    po_date=row["date"],
                    subtotal_paise=row["subtotal_paise"],
                    tax_total_paise=row["tax_total_paise"],
                    total_amount_paise=row["total_amount_paise"],
                    line_items_json=json.dumps(row["line_items"]),
                    file_source=row["file_source"],
                    confidence_score=row["confidence_score"]
                )
                db.add(po)
                created_items.append({"type": "PO", "number": po.po_number})
            elif doc_type == "PAYMENT":
                pay = Payment(
                    payment_reference=row["number"],
                    invoice_reference=row.get("po_number_reference"),
                    vendor_raw=row["vendor_raw"],
                    vendor_normalized=row["vendor_normalized"],
                    payment_date=row["date"],
                    amount_paid_paise=row["total_amount_paise"],
                    payment_method=row.get("payment_method", "NEFT")
                )
                db.add(pay)
                created_items.append({"type": "PAYMENT", "number": pay.payment_reference})
            else:
                inv = Invoice(
                    invoice_number=row["number"],
                    po_number_reference=row.get("po_number_reference"),
                    vendor_raw=row["vendor_raw"],
                    vendor_normalized=row["vendor_normalized"],
                    invoice_date=row["date"],
                    due_date=row.get("due_date"),
                    subtotal_paise=row["subtotal_paise"],
                    tax_total_paise=row["tax_total_paise"],
                    total_amount_paise=row["total_amount_paise"],
                    line_items_json=json.dumps(row["line_items"]),
                    file_source=row["file_source"],
                    confidence_score=row["confidence_score"],
                    needs_extraction_review=row["needs_extraction_review"]
                )
                db.add(inv)
                created_items.append({"type": "INVOICE", "number": inv.invoice_number})

    else:
        # Single PDF or Image
        data = extracted_result["data"]
        if doc_type == "PO":
            po = PurchaseOrder(
                po_number=data["po_number"] or f"PO-{file.filename[:6]}",
                vendor_raw=data["vendor_raw"],
                vendor_normalized=normalize_vendor(data["vendor_raw"]),
                po_date=data["date"] or "2026-05-01",
                subtotal_paise=data["subtotal_paise"],
                tax_total_paise=data["tax_total_paise"],
                total_amount_paise=data["total_amount_paise"],
                line_items_json=json.dumps(data.get("line_items", [])),
                file_source=file.filename,
                confidence_score=data["confidence_score"]
            )
            db.add(po)
            created_items.append({"type": "PO", "number": po.po_number})
        else:
            inv = Invoice(
                invoice_number=data["invoice_number"] or f"INV-{file.filename[:6]}",
                po_number_reference=data.get("po_number"),
                vendor_raw=data["vendor_raw"],
                vendor_normalized=normalize_vendor(data["vendor_raw"]),
                invoice_date=data["date"] or "2026-05-01",
                due_date=data.get("due_date"),
                subtotal_paise=data["subtotal_paise"],
                tax_total_paise=data["tax_total_paise"],
                total_amount_paise=data["total_amount_paise"],
                line_items_json=json.dumps(data.get("line_items", [])),
                file_source=file.filename,
                confidence_score=data["confidence_score"],
                needs_extraction_review=data["needs_extraction_review"]
            )
            db.add(inv)
            created_items.append({"type": "INVOICE", "number": inv.invoice_number})

    # Log action to audit
    audit = AuditLog(
        action_type="DOCUMENT_UPLOAD",
        target_type=doc_type,
        target_id=file.filename,
        user_name="AP Specialist",
        details=f"Uploaded {file.filename} ({len(created_items)} records created)"
    )
    db.add(audit)
    db.commit()

    return {
        "status": "success",
        "file": file.filename,
        "created_records_count": len(created_items),
        "items": created_items
    }


@router.get("/invoices")
def list_invoices(db: Session = Depends(get_db)):
    """List all extracted invoices with formatted currency."""
    invoices = db.query(Invoice).order_by(Invoice.id.desc()).all()
    results = []
    for inv in invoices:
        results.append({
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "po_number_reference": inv.po_number_reference,
            "vendor_raw": inv.vendor_raw,
            "vendor_normalized": inv.vendor_normalized,
            "invoice_date": inv.invoice_date,
            "due_date": inv.due_date,
            "currency": inv.currency,
            "subtotal_paise": inv.subtotal_paise,
            "tax_total_paise": inv.tax_total_paise,
            "total_amount_paise": inv.total_amount_paise,
            "total_amount_formatted": format_currency_inr(inv.total_amount_paise),
            "line_items": inv.line_items,
            "status": inv.status,
            "confidence_score": inv.confidence_score,
            "needs_extraction_review": inv.needs_extraction_review,
            "file_source": inv.file_source,
            "created_at": inv.created_at
        })
    return results


@router.get("/purchase-orders")
def list_purchase_orders(db: Session = Depends(get_db)):
    """List all purchase orders."""
    pos = db.query(PurchaseOrder).order_by(PurchaseOrder.id.desc()).all()
    results = []
    for po in pos:
        results.append({
            "id": po.id,
            "po_number": po.po_number,
            "vendor_raw": po.vendor_raw,
            "vendor_normalized": po.vendor_normalized,
            "po_date": po.po_date,
            "currency": po.currency,
            "subtotal_paise": po.subtotal_paise,
            "tax_total_paise": po.tax_total_paise,
            "total_amount_paise": po.total_amount_paise,
            "total_amount_formatted": format_currency_inr(po.total_amount_paise),
            "line_items": po.line_items,
            "status": po.status,
            "confidence_score": po.confidence_score,
            "file_source": po.file_source,
            "created_at": po.created_at
        })
    return results


@router.get("/payments")
def list_payments(db: Session = Depends(get_db)):
    """List all payment records."""
    payments = db.query(Payment).order_by(Payment.id.desc()).all()
    results = []
    for pay in payments:
        results.append({
            "id": pay.id,
            "payment_reference": pay.payment_reference,
            "invoice_reference": pay.invoice_reference,
            "vendor_raw": pay.vendor_raw,
            "vendor_normalized": pay.vendor_normalized,
            "payment_date": pay.payment_date,
            "amount_paid_paise": pay.amount_paid_paise,
            "amount_paid_formatted": format_currency_inr(pay.amount_paid_paise),
            "payment_method": pay.payment_method,
            "matched_invoice_id": pay.matched_invoice_id,
            "status": pay.status,
            "created_at": pay.created_at
        })
    return results


@router.put("/invoices/{invoice_id}/correct-extraction")
def correct_extraction(
    invoice_id: int,
    correction: ExtractionCorrectionRequest,
    db: Session = Depends(get_db)
):
    """
    Allow user to review and correct extraction errors before matching begins.
    """
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    old_data = {
        "vendor": inv.vendor_raw,
        "po_ref": inv.po_number_reference,
        "amount": inv.total_amount_paise
    }

    if correction.vendor_raw is not None:
        inv.vendor_raw = correction.vendor_raw
        inv.vendor_normalized = normalize_vendor(correction.vendor_raw)
    if correction.po_number_reference is not None:
        inv.po_number_reference = correction.po_number_reference
    if correction.invoice_date is not None:
        inv.invoice_date = normalize_date(correction.invoice_date) or inv.invoice_date
    if correction.due_date is not None:
        inv.due_date = normalize_date(correction.due_date)
    if correction.total_amount_paise is not None:
        inv.total_amount_paise = correction.total_amount_paise
    if correction.line_items is not None:
        inv.line_items = correction.line_items

    # Mark as human-verified
    inv.needs_extraction_review = False
    inv.confidence_score = 1.0

    # Log to audit trail
    audit = AuditLog(
        action_type="EXTRACTION_CORRECTED",
        target_type="INVOICE",
        target_id=inv.invoice_number,
        user_name="AP Reviewer",
        details=f"Corrected extracted fields. Before: {old_data}, Now verified by human."
    )
    db.add(audit)
    db.commit()

    return {"status": "success", "message": "Extraction corrected and verified", "invoice_id": inv.id}
