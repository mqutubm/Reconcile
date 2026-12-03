"""
Settings and Tolerance Configuration Router.
Design Principle:
Tunable sensitivity. Organizations can adjust tolerances to balance missed errors against false alarms.
Default: 1% or Rs. 10 (1000 paise), whichever is greater.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import json

from ..db.database import get_db
from ..db.models import SystemSettings, AuditLog
from ..schemas.reconciliation import SystemSettingsSchema, SystemSettingsUpdate
from ..core.money import paise_to_rupees, rupees_to_paise

router = APIRouter(prefix="/api/settings", tags=["settings"])


def get_or_create_settings(db: Session) -> SystemSettings:
    settings = db.query(SystemSettings).first()
    if not settings:
        settings = SystemSettings(
            tolerance_percentage=1.0,
            min_tolerance_paise=1000,
            enable_ml_anomaly=True,
            gst_allowed_rates_json=json.dumps([5, 12, 18, 28])
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("", response_model=SystemSettingsSchema)
def get_settings(db: Session = Depends(get_db)):
    settings = get_or_create_settings(db)
    return {
        "tolerance_percentage": settings.tolerance_percentage,
        "min_tolerance_paise": settings.min_tolerance_paise,
        "min_tolerance_rupees": paise_to_rupees(settings.min_tolerance_paise),
        "enable_ml_anomaly": settings.enable_ml_anomaly,
        "gst_allowed_rates": settings.gst_allowed_rates
    }


@router.put("", response_model=SystemSettingsSchema)
def update_settings(update_data: SystemSettingsUpdate, db: Session = Depends(get_db)):
    settings = get_or_create_settings(db)
    changes = []

    if update_data.tolerance_percentage is not None:
        old_val = settings.tolerance_percentage
        settings.tolerance_percentage = update_data.tolerance_percentage
        changes.append(f"Tolerance % changed from {old_val}% to {update_data.tolerance_percentage}%")

    if update_data.min_tolerance_rupees is not None:
        old_p = settings.min_tolerance_paise
        settings.min_tolerance_paise = rupees_to_paise(update_data.min_tolerance_rupees)
        changes.append(f"Min tolerance changed from Rs.{paise_to_rupees(old_p)} to Rs.{update_data.min_tolerance_rupees}")
    elif update_data.min_tolerance_paise is not None:
        settings.min_tolerance_paise = update_data.min_tolerance_paise

    if update_data.enable_ml_anomaly is not None:
        settings.enable_ml_anomaly = update_data.enable_ml_anomaly
        changes.append(f"ML Anomaly set to {update_data.enable_ml_anomaly}")

    if update_data.gst_allowed_rates is not None:
        settings.gst_allowed_rates = update_data.gst_allowed_rates
        changes.append(f"GST rates updated to {update_data.gst_allowed_rates}")

    settings.updated_at = datetime.utcnow()

    # Log to audit trail
    if changes:
        audit = AuditLog(
            action_type="TOLERANCE_UPDATED",
            target_type="SETTINGS",
            target_id="SYSTEM",
            user_name="Finance Admin",
            details="; ".join(changes)
        )
        db.add(audit)

    db.commit()
    db.refresh(settings)

    return {
        "tolerance_percentage": settings.tolerance_percentage,
        "min_tolerance_paise": settings.min_tolerance_paise,
        "min_tolerance_rupees": paise_to_rupees(settings.min_tolerance_paise),
        "enable_ml_anomaly": settings.enable_ml_anomaly,
        "gst_allowed_rates": settings.gst_allowed_rates
    }
