"""
Dashboard & Analytics Endpoints for Reconcile.
Provides AP match rates, open cases by type, value of money at risk, and recent activity.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..db.database import get_db
from ..db.models import Invoice, Discrepancy, AuditLog
from ..core.money import format_currency_inr
from ..schemas.reconciliation import DashboardMetricsSchema

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/metrics")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    """
    Compute AP reconciliation operational metrics.
    """
    total_invs = db.query(Invoice).count()
    matched_invs = db.query(Invoice).filter(Invoice.status == "MATCHED").count()
    
    # Open discrepancies
    open_cases = db.query(Discrepancy).filter(Discrepancy.status == "PENDING_REVIEW").all()
    open_count = len(open_cases)
    resolved_count = db.query(Discrepancy).filter(Discrepancy.status.in_(["APPROVED", "REJECTED", "RESOLVED"])).count()

    # Match rate
    match_rate = round((matched_invs / float(total_invs) * 100.0), 1) if total_invs > 0 else 100.0

    # Total money at risk (sum of absolute gap_paise of open cases)
    money_at_risk_paise = sum(abs(c.gap_paise) for c in open_cases)

    # Cases grouped by discrepancy type
    cases_by_type = {}
    for c in open_cases:
        cases_by_type[c.discrepancy_type] = cases_by_type.get(c.discrepancy_type, 0) + 1

    # Cases grouped by severity
    cases_by_severity = {
        "CRITICAL": sum(1 for c in open_cases if c.severity == "CRITICAL"),
        "HIGH": sum(1 for c in open_cases if c.severity == "HIGH"),
        "MEDIUM": sum(1 for c in open_cases if c.severity == "MEDIUM"),
        "LOW": sum(1 for c in open_cases if c.severity == "LOW")
    }

    # Cases grouped by status
    all_cases = db.query(Discrepancy).all()
    cases_by_status = {}
    for c in all_cases:
        cases_by_status[c.status] = cases_by_status.get(c.status, 0) + 1

    # Recent activity from audit log
    recent_logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(8).all()
    recent_activity = [{
        "id": l.id,
        "timestamp": l.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "user_name": l.user_name,
        "action_type": l.action_type,
        "target_id": l.target_id,
        "details": l.details
    } for l in recent_logs]

    return {
        "total_invoices": total_invs,
        "fully_matched_count": matched_invs,
        "open_discrepancies_count": open_count,
        "resolved_cases_count": resolved_count,
        "match_rate_percentage": match_rate,
        "money_at_risk_paise": money_at_risk_paise,
        "money_at_risk_formatted": format_currency_inr(money_at_risk_paise),
        "cases_by_type": cases_by_type,
        "cases_by_severity": cases_by_severity,
        "cases_by_status": cases_by_status,
        "recent_activity": recent_activity
    }
