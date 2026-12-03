"""
SQLAlchemy models for Reconcile: AI-Based Invoice Reconciliation System.
All monetary amounts are strictly stored as integer paise.
"""

from datetime import datetime
import json
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String(100), unique=True, index=True, nullable=False)
    vendor_raw = Column(String(255), nullable=False)
    vendor_normalized = Column(String(255), index=True, nullable=False)
    po_date = Column(String(20), nullable=False)
    currency = Column(String(10), default="INR")
    
    # Monetary amounts in integer paise
    subtotal_paise = Column(Integer, default=0, nullable=False)
    tax_total_paise = Column(Integer, default=0, nullable=False)
    total_amount_paise = Column(Integer, default=0, nullable=False)
    
    # JSON-encoded line items
    line_items_json = Column(Text, default="[]")
    
    status = Column(String(50), default="OPEN")  # OPEN, MATCHED, DISCREPANCY
    confidence_score = Column(Float, default=1.0)
    file_source = Column(String(255), default="manual")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    invoices = relationship("Invoice", back_populates="matched_po")

    @property
    def line_items(self):
        try:
            return json.loads(self.line_items_json)
        except Exception:
            return []

    @line_items.setter
    def line_items(self, val):
        self.line_items_json = json.dumps(val)


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(100), index=True, nullable=False)
    po_number_reference = Column(String(100), index=True, nullable=True)
    vendor_raw = Column(String(255), nullable=False)
    vendor_normalized = Column(String(255), index=True, nullable=False)
    invoice_date = Column(String(20), nullable=False)
    due_date = Column(String(20), nullable=True)
    currency = Column(String(10), default="INR")
    
    # Monetary amounts in integer paise
    subtotal_paise = Column(Integer, default=0, nullable=False)
    tax_total_paise = Column(Integer, default=0, nullable=False)
    total_amount_paise = Column(Integer, default=0, nullable=False)
    
    # JSON-encoded line items
    line_items_json = Column(Text, default="[]")
    
    matched_po_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=True)
    confidence_score = Column(Float, default=1.0)
    file_source = Column(String(255), default="manual")
    status = Column(String(50), default="PENDING_MATCH")  # PENDING_MATCH, MATCHED, DISCREPANCY, APPROVED, REJECTED, ESCALATED
    needs_extraction_review = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    matched_po = relationship("PurchaseOrder", back_populates="invoices")
    discrepancies = relationship("Discrepancy", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="matched_invoice")

    @property
    def line_items(self):
        try:
            return json.loads(self.line_items_json)
        except Exception:
            return []

    @line_items.setter
    def line_items(self, val):
        self.line_items_json = json.dumps(val)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    payment_reference = Column(String(100), unique=True, index=True, nullable=False)
    invoice_reference = Column(String(100), index=True, nullable=True)
    vendor_raw = Column(String(255), nullable=False)
    vendor_normalized = Column(String(255), index=True, nullable=False)
    payment_date = Column(String(20), nullable=False)
    amount_paid_paise = Column(Integer, default=0, nullable=False)
    payment_method = Column(String(50), default="NEFT")
    matched_invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    status = Column(String(50), default="RECORDED")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    matched_invoice = relationship("Invoice", back_populates="payments")


class Discrepancy(Base):
    __tablename__ = "discrepancies"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(50), unique=True, index=True, nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    po_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True)
    
    # Types:
    # AMOUNT_MISMATCH, UNIT_PRICE_MISMATCH, QUANTITY_MISMATCH,
    # UNMATCHED_PO, DUPLICATE_INVOICE, TAX_CALCULATION_ERROR,
    # MISSING_PAYMENT, OVERPAYMENT, ANOMALY_UNUSUAL_AMOUNT
    discrepancy_type = Column(String(100), index=True, nullable=False)
    
    # Severity: CRITICAL, HIGH, MEDIUM, LOW
    severity = Column(String(20), default="MEDIUM", nullable=False)
    severity_score = Column(Float, default=0.5)
    
    expected_value = Column(String(255), nullable=False)
    received_value = Column(String(255), nullable=False)
    gap_paise = Column(Integer, default=0, nullable=False)
    affected_line_or_field = Column(String(255), nullable=False)
    
    ai_explanation = Column(Text, nullable=False)
    explanation_source = Column(String(50), default="DETERMINISTIC_TEMPLATE")  # LLM_VERIFIED, DETERMINISTIC_TEMPLATE
    suggested_action = Column(String(255), nullable=False)
    
    status = Column(String(50), default="PENDING_REVIEW", index=True)  # PENDING_REVIEW, APPROVED, REJECTED, ESCALATED, RESOLVED
    reviewer_decision = Column(String(50), nullable=True)  # APPROVE, REJECT, ESCALATE
    reviewer_notes = Column(Text, nullable=True)
    reviewer_name = Column(String(100), nullable=True)
    decided_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    invoice = relationship("Invoice", back_populates="discrepancies")
    po = relationship("PurchaseOrder")
    payment = relationship("Payment")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    user_name = Column(String(100), default="System", nullable=False)
    action_type = Column(String(100), nullable=False)
    target_type = Column(String(50), nullable=False)
    target_id = Column(String(100), nullable=False)
    details = Column(Text, nullable=False)


class SystemSettings(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    tolerance_percentage = Column(Float, default=1.0)
    min_tolerance_paise = Column(Integer, default=1000)  # Rs. 10
    enable_ml_anomaly = Column(Boolean, default=True)
    gst_allowed_rates_json = Column(String(100), default="[5, 12, 18, 28]")
    updated_at = Column(DateTime, default=datetime.utcnow)

    @property
    def gst_allowed_rates(self):
        try:
            return json.loads(self.gst_allowed_rates_json)
        except Exception:
            return [5, 12, 18, 28]

    @gst_allowed_rates.setter
    def gst_allowed_rates(self, val):
        self.gst_allowed_rates_json = json.dumps(val)
