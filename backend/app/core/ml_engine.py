"""
Machine Learning Layer for Reconcile.
1. Isolation Forest Anomaly Detection: Detects subtle multivariate patterns rules cannot express
   (e.g., an invoice that is unusually large for a particular vendor or has abnormal line structures).
2. Severity Estimation Classifier: Ranks cases so high-risk discrepancies appear first in the review queue.
"""

from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.ensemble import IsolationForest


class InvoiceAnomalyDetector:
    """
    Trained Isolation Forest model for detecting financial anomalies across vendors.
    """
    def __init__(self, contamination: float = 0.08):
        self.model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )
        self.is_fitted = False
        self.vendor_stats: Dict[str, Dict[str, float]] = {}

    def _extract_features(
        self,
        invoice: Dict[str, Any],
        matched_po: Optional[Dict[str, Any]] = None
    ) -> np.ndarray:
        """
        Extract numerical feature vector:
        1. Amount in paise (scaled log)
        2. Ratio to vendor mean amount
        3. Ratio of Invoice Amount to PO Amount
        4. Tax to Subtotal ratio
        5. Number of line items
        """
        vendor = invoice.get("vendor_normalized", "Unknown")
        inv_total = invoice.get("total_amount_paise", 0)
        subtotal = max(1, invoice.get("subtotal_paise", 0))
        tax = invoice.get("tax_total_paise", 0)
        lines = len(invoice.get("line_items", []))

        # Vendor mean ratio
        v_mean = self.vendor_stats.get(vendor, {}).get("mean_paise", float(inv_total))
        vendor_ratio = (inv_total / v_mean) if v_mean > 0 else 1.0

        # PO ratio
        if matched_po and matched_po.get("total_amount_paise", 0) > 0:
            po_ratio = inv_total / float(matched_po.get("total_amount_paise", 1))
        else:
            po_ratio = 1.0

        tax_ratio = tax / float(subtotal)
        log_amount = np.log1p(inv_total / 100.0)

        return np.array([log_amount, vendor_ratio, po_ratio, tax_ratio, float(lines)])

    def fit_baseline(self, historical_invoices: List[Dict[str, Any]]):
        """Fit model and calculate vendor historical statistics."""
        if not historical_invoices:
            return

        # Calculate vendor averages
        v_totals: Dict[str, List[int]] = {}
        for inv in historical_invoices:
            v = inv.get("vendor_normalized", "Unknown")
            amt = inv.get("total_amount_paise", 0)
            v_totals.setdefault(v, []).append(amt)

        for v, amounts in v_totals.items():
            self.vendor_stats[v] = {
                "mean_paise": float(np.mean(amounts)),
                "std_paise": float(np.std(amounts)) if len(amounts) > 1 else 0.0
            }

        # Build feature matrix
        X = []
        for inv in historical_invoices:
            feat = self._extract_features(inv)
            X.append(feat)

        if len(X) >= 10:
            X_arr = np.array(X)
            self.model.fit(X_arr)
            self.is_fitted = True

    def detect_anomaly(
        self,
        invoice: Dict[str, Any],
        matched_po: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluate if an invoice is anomalous.
        Returns discrepancy dict if anomalous, else None.
        """
        vendor = invoice.get("vendor_normalized", "Unknown")
        inv_total = invoice.get("total_amount_paise", 0)
        
        # Check vendor mean deviation
        v_stat = self.vendor_stats.get(vendor)
        is_vendor_spike = False
        vendor_mean = 0
        if v_stat and v_stat["mean_paise"] > 0:
            vendor_mean = int(v_stat["mean_paise"])
            # Unusually large: more than 2.8x historical vendor average
            if inv_total > (vendor_mean * 2.8) and (inv_total - vendor_mean) > 1000000:  # Rs. 10,000+ gap
                is_vendor_spike = True

        if not self.is_fitted and not is_vendor_spike:
            return None

        features = self._extract_features(invoice, matched_po).reshape(1, -1)
        
        is_model_anomaly = False
        anomaly_score = 0.0
        if self.is_fitted:
            pred = self.model.predict(features)[0]  # -1 for anomaly, 1 for normal
            score = self.model.decision_function(features)[0]
            # More negative score indicates higher anomaly
            anomaly_score = float(-score)
            if pred == -1 and score < -0.05:
                is_model_anomaly = True

        if is_vendor_spike or is_model_anomaly:
            from .money import format_currency_inr
            expected_desc = f"Historical vendor avg {format_currency_inr(vendor_mean)}" if vendor_mean > 0 else "Normal vendor billing range"
            return {
                "discrepancy_type": "ANOMALY_UNUSUAL_AMOUNT",
                "severity": "HIGH" if is_vendor_spike else "MEDIUM",
                "severity_score": min(0.95, 0.65 + max(0.0, anomaly_score * 0.5)),
                "expected_value": expected_desc,
                "received_value": f"{format_currency_inr(inv_total)} (Statistical Outlier)",
                "gap_paise": abs(inv_total - vendor_mean) if vendor_mean > 0 else 0,
                "affected_line_or_field": "Vendor Historical Pattern",
                "suggested_action": "Escalate to Finance Controller to verify unusual billing surge"
            }

        return None


def calculate_severity_score(
    discrepancy_type: str,
    gap_paise: int,
    po_total_paise: int = 0
) -> Dict[str, Any]:
    """
    Estimate severity score (0.0 to 1.0) and tier (CRITICAL, HIGH, MEDIUM, LOW)
    so the most important cases appear first in the review queue.
    """
    type_base_scores = {
        "DUPLICATE_INVOICE": 0.95,
        "OVERPAYMENT": 0.90,
        "AMOUNT_MISMATCH": 0.75,
        "UNMATCHED_PO": 0.70,
        "ANOMALY_UNUSUAL_AMOUNT": 0.68,
        "TAX_CALCULATION_ERROR": 0.65,
        "UNIT_PRICE_MISMATCH": 0.60,
        "QUANTITY_MISMATCH": 0.55,
        "MISSING_OR_PARTIAL_PAYMENT": 0.50
    }

    base = type_base_scores.get(discrepancy_type, 0.5)
    
    # Financial impact modifier: adds up to +0.3 based on gap amount
    # Rs. 100,000 (10,000,000 paise) = +0.25
    rupees_gap = abs(gap_paise) / 100.0
    impact_bonus = min(0.25, (rupees_gap / 100000.0) * 0.25)
    
    # Percentage gap modifier if PO total is known
    pct_bonus = 0.0
    if po_total_paise > 0 and gap_paise > 0:
        pct = (gap_paise / float(po_total_paise)) * 100.0
        if pct > 20.0:
            pct_bonus = 0.15
        elif pct > 5.0:
            pct_bonus = 0.08

    final_score = min(0.99, max(0.1, base + impact_bonus + pct_bonus))

    if final_score >= 0.85:
        tier = "CRITICAL"
    elif final_score >= 0.65:
        tier = "HIGH"
    elif final_score >= 0.40:
        tier = "MEDIUM"
    else:
        tier = "LOW"

    return {
        "severity": tier,
        "severity_score": round(final_score, 3)
    }


# Global anomaly detector instance
anomaly_detector = InvoiceAnomalyDetector()
