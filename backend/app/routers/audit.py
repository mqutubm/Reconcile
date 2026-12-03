"""
Audit Trail and CSV Export Router.
Design Principle:
Accountability by design. There are no silent corrections, and every decision is logged.
Records can be exported as CSV.
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
import io
import csv

from ..db.database import get_db
from ..db.models import AuditLog, Discrepancy, Invoice
from ..core.money import format_currency_inr, paise_to_rupees

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/logs")
def list_audit_logs(limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve permanent audit trail."""
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return [{
        "id": l.id,
        "timestamp": l.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "user_name": l.user_name,
        "action_type": l.action_type,
        "target_type": l.target_type,
        "target_id": l.target_id,
        "details": l.details
    } for l in logs]


@router.get("/export-csv")
def export_reconciliation_csv(db: Session = Depends(get_db)):
    """
    Export all reconciliation cases and decisions to CSV.
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers
    writer.writerow([
        "Case ID",
        "Invoice Number",
        "PO Number",
        "Vendor",
        "Discrepancy Type",
        "Severity",
        "Expected Value",
        "Received Value",
        "Gap (Paise)",
        "Gap (Rupees)",
        "Affected Field",
        "Explanation",
        "Suggested Action",
        "Status",
        "Reviewer Name",
        "Reviewer Decision",
        "Reviewer Notes",
        "Decided At"
    ])

    discrepancies = db.query(Discrepancy).order_by(Discrepancy.id.desc()).all()
    for d in discrepancies:
        inv = d.invoice
        po = d.po
        writer.writerow([
            d.case_id,
            inv.invoice_number if inv else "N/A",
            po.po_number if po else "N/A",
            inv.vendor_normalized if inv else "N/A",
            d.discrepancy_type,
            d.severity,
            d.expected_value,
            d.received_value,
            d.gap_paise,
            paise_to_rupees(d.gap_paise),
            d.affected_line_or_field,
            d.ai_explanation,
            d.suggested_action,
            d.status,
            d.reviewer_name or "",
            d.reviewer_decision or "",
            d.reviewer_notes or "",
            d.decided_at.strftime("%Y-%m-%d %H:%M:%S") if d.decided_at else ""
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=reconcile_cases_report.csv"}
    )


@router.get("/export-audit-csv")
def export_audit_trail_csv(db: Session = Depends(get_db)):
    """Export the permanent audit trail to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Log ID", "Timestamp", "User", "Action Type", "Target Type", "Target ID", "Details"])
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).all()
    for l in logs:
        writer.writerow([
            l.id,
            l.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
            l.user_name,
            l.action_type,
            l.target_type,
            l.target_id,
            l.details
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=reconcile_audit_trail.csv"}
    )
