"""
Pydantic Schemas for Reconcile API.
"""

from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from datetime import datetime


class LineItemSchema(BaseModel):
    item_name: str
    description: Optional[str] = ""
    quantity: float
    unit: str = "pcs"
    unit_price_paise: int
    unit_price_rupees: Optional[float] = None
    tax_rate_percent: float = 18.0
    amount_paise: int
    amount_rupees: Optional[float] = None


class POCreate(BaseModel):
    po_number: str
    vendor_raw: str
    po_date: str
    currency: str = "INR"
    subtotal_paise: Optional[int] = None
    tax_total_paise: Optional[int] = None
    total_amount_paise: Optional[int] = None
    line_items: List[LineItemSchema] = []
    file_source: Optional[str] = "manual"


class POSchema(BaseModel):
    id: int
    po_number: str
    vendor_raw: str
    vendor_normalized: str
    po_date: str
    currency: str
    subtotal_paise: int
    tax_total_paise: int
    total_amount_paise: int
    total_amount_formatted: str
    line_items: List[Dict[str, Any]]
    status: str
    confidence_score: float
    file_source: str
    created_at: datetime

    class Config:
        from_attributes = True


class InvoiceCreate(BaseModel):
    invoice_number: str
    po_number_reference: Optional[str] = None
    vendor_raw: str
    invoice_date: str
    due_date: Optional[str] = None
    currency: str = "INR"
    subtotal_paise: Optional[int] = None
    tax_total_paise: Optional[int] = None
    total_amount_paise: Optional[int] = None
    line_items: List[LineItemSchema] = []
    confidence_score: Optional[float] = 1.0
    file_source: Optional[str] = "manual"


class InvoiceSchema(BaseModel):
    id: int
    invoice_number: str
    po_number_reference: Optional[str] = None
    vendor_raw: str
    vendor_normalized: str
    invoice_date: str
    due_date: Optional[str] = None
    currency: str
    subtotal_paise: int
    tax_total_paise: int
    total_amount_paise: int
    total_amount_formatted: str
    line_items: List[Dict[str, Any]]
    matched_po_id: Optional[int] = None
    confidence_score: float
    file_source: str
    status: str
    needs_extraction_review: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    payment_reference: str
    invoice_reference: Optional[str] = None
    vendor_raw: str
    payment_date: str
    amount_paid_paise: Optional[int] = None
    amount_paid_rupees: Optional[float] = None
    payment_method: str = "NEFT"


class PaymentSchema(BaseModel):
    id: int
    payment_reference: str
    invoice_reference: Optional[str] = None
    vendor_raw: str
    vendor_normalized: str
    payment_date: str
    amount_paid_paise: int
    amount_paid_formatted: str
    payment_method: str
    matched_invoice_id: Optional[int] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class DiscrepancySchema(BaseModel):
    id: int
    case_id: str
    invoice_id: int
    po_id: Optional[int] = None
    payment_id: Optional[int] = None
    discrepancy_type: str
    severity: str
    severity_score: float
    expected_value: str
    received_value: str
    gap_paise: int
    gap_formatted: str
    affected_line_or_field: str
    ai_explanation: str
    explanation_source: str
    suggested_action: str
    status: str
    reviewer_decision: Optional[str] = None
    reviewer_notes: Optional[str] = None
    reviewer_name: Optional[str] = None
    decided_at: Optional[datetime] = None
    created_at: datetime
    
    # Associated document summaries for side-by-side view
    invoice_details: Optional[Dict[str, Any]] = None
    po_details: Optional[Dict[str, Any]] = None
    payment_details: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ReviewActionRequest(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT, or ESCALATE")
    reviewer_name: str = Field(..., description="Name of the accounts payable reviewer")
    notes: Optional[str] = Field("", description="Optional justification or decision notes")


class ExtractionCorrectionRequest(BaseModel):
    vendor_raw: Optional[str] = None
    po_number_reference: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    total_amount_paise: Optional[int] = None
    line_items: Optional[List[Dict[str, Any]]] = None


class SystemSettingsSchema(BaseModel):
    tolerance_percentage: float
    min_tolerance_paise: int
    min_tolerance_rupees: float
    enable_ml_anomaly: bool
    gst_allowed_rates: List[int]

    class Config:
        from_attributes = True


class SystemSettingsUpdate(BaseModel):
    tolerance_percentage: Optional[float] = None
    min_tolerance_paise: Optional[int] = None
    min_tolerance_rupees: Optional[float] = None
    enable_ml_anomaly: Optional[bool] = None
    gst_allowed_rates: Optional[List[int]] = None


class DashboardMetricsSchema(BaseModel):
    total_invoices: int
    fully_matched_count: int
    open_discrepancies_count: int
    resolved_cases_count: int
    match_rate_percentage: float
    money_at_risk_paise: int
    money_at_risk_formatted: str
    cases_by_type: Dict[str, int]
    cases_by_severity: Dict[str, int]
    cases_by_status: Dict[str, int]
    recent_activity: List[Dict[str, Any]]


class EvaluationResultSchema(BaseModel):
    total_synthetic_samples: int
    total_injected_errors: int
    overall_accuracy: float
    rules_only_f1: float
    rules_plus_ml_f1: float
    by_type_metrics: Dict[str, Dict[str, float]]
    tricky_test_results: List[Dict[str, Any]]
    ocr_accuracy_metrics: Dict[str, float]
