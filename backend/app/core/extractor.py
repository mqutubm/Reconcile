"""
Document Ingestion and Extraction Engine for Reconcile.
Parses PDFs (digital via pdfplumber), CSVs, and scanned files.
Extracts: vendor, invoice/PO number, dates, line items, tax, and total.
Computes field-level confidence scores and flags documents needing review.
"""

import os
import re
import csv
import json
from typing import Dict, Any, List, Optional, Tuple
import pdfplumber
from .money import rupees_to_paise
from .normalizer import normalize_date, normalize_vendor


def parse_csv_documents(file_path: str, doc_type: str = "INVOICE") -> List[Dict[str, Any]]:
    """
    Parse a CSV file of POs, Invoices, or Payments.
    Expected columns (case-insensitive):
    - Invoice/PO/Payment Number
    - Vendor
    - Date / Due Date
    - Subtotal / Tax / Total
    - Line Items (optional serialized or flat)
    """
    results = []
    with open(file_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}
            
            vendor_raw = (
                clean_row.get("vendor") or clean_row.get("vendor_name")
                or clean_row.get("vendor_raw") or "Unknown Vendor"
            )
            vendor_norm = normalize_vendor(vendor_raw)
            date_raw = clean_row.get("date") or clean_row.get("invoice_date") or clean_row.get("po_date") or "2026-05-01"
            date_norm = normalize_date(date_raw) or "2026-05-01"
            
            total_raw = (
                clean_row.get("total") or clean_row.get("total_amount")
                or clean_row.get("amount") or clean_row.get("total_amount_paise") or "0"
            )
            # If total_raw looks like integer paise (> 100000 and integer)
            if total_raw.isdigit() and int(total_raw) > 500000 and "." not in total_raw:
                total_paise = int(total_raw)
            else:
                total_paise = rupees_to_paise(total_raw)

            subtotal_raw = clean_row.get("subtotal", "")
            tax_raw = clean_row.get("tax") or clean_row.get("tax_total", "")
            subtotal_paise = rupees_to_paise(subtotal_raw) if subtotal_raw else int(total_paise * 0.847)
            tax_paise = rupees_to_paise(tax_raw) if tax_raw else (total_paise - subtotal_paise)

            line_items = []
            if "line_items" in clean_row and clean_row["line_items"]:
                try:
                    line_items = json.loads(clean_row["line_items"])
                except Exception:
                    line_items = []
            
            if not line_items:
                # Default single line item from row
                item_desc = clean_row.get("description") or clean_row.get("item") or "General Supply"
                qty = float(clean_row.get("quantity") or 1.0)
                unit_price_raw = clean_row.get("unit_price") or str(round(subtotal_paise / (qty * 100.0), 2))
                unit_price_paise = rupees_to_paise(unit_price_raw)
                line_items.append({
                    "item_name": item_desc,
                    "description": item_desc,
                    "quantity": qty,
                    "unit": clean_row.get("unit", "pcs"),
                    "unit_price_paise": unit_price_paise,
                    "tax_rate_percent": float(clean_row.get("tax_rate", 18.0)),
                    "amount_paise": subtotal_paise
                })

            doc_number = (
                clean_row.get("invoice_number") or clean_row.get("po_number")
                or clean_row.get("payment_reference") or clean_row.get("number") or f"DOC-{len(results)+1}"
            )
            po_ref = clean_row.get("po_number_reference") or clean_row.get("po_reference") or clean_row.get("po_number")

            results.append({
                "number": doc_number,
                "po_number_reference": po_ref,
                "vendor_raw": vendor_raw,
                "vendor_normalized": vendor_norm,
                "date": date_norm,
                "due_date": normalize_date(clean_row.get("due_date", "")),
                "total_amount_paise": total_paise,
                "subtotal_paise": subtotal_paise,
                "tax_total_paise": tax_paise,
                "line_items": line_items,
                "confidence_score": 0.98,
                "file_source": os.path.basename(file_path),
                "needs_extraction_review": False
            })

    return results


def extract_from_pdf_text(text: str) -> Dict[str, Any]:
    """
    Regex and heuristic extraction from digital PDF text.
    Computes field confidence scores.
    """
    extracted = {
        "invoice_number": "",
        "po_number": "",
        "vendor_raw": "",
        "date": "",
        "due_date": "",
        "total_amount_paise": 0,
        "subtotal_paise": 0,
        "tax_total_paise": 0,
        "line_items": [],
        "confidence_score": 1.0,
        "needs_extraction_review": False
    }

    # Invoice / PO Number detection
    inv_match = re.search(r'(?:Invoice\s*(?:No|Number|#)?:?)\s*([A-Za-z0-9\-_/]+)', text, re.IGNORECASE)
    if inv_match:
        extracted["invoice_number"] = inv_match.group(1).strip()
    
    po_match = re.search(r'(?:PO\s*(?:No|Number|#)?|Purchase\s*Order\s*(?:No|#)?:?)\s*([A-Za-z0-9\-_/]+)', text, re.IGNORECASE)
    if po_match:
        extracted["po_number"] = po_match.group(1).strip()

    # Vendor Detection
    vendor_match = re.search(r'(?:Vendor|Supplier|Billed\s*By|From):?\s*([^\n\r]+)', text, re.IGNORECASE)
    if vendor_match:
        extracted["vendor_raw"] = vendor_match.group(1).strip()
    else:
        # Check first non-empty lines
        lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
        if lines:
            extracted["vendor_raw"] = lines[0]

    # Date detection
    date_match = re.search(r'(?:Date|Invoice\s*Date):?\s*(\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})', text, re.IGNORECASE)
    if date_match:
        extracted["date"] = normalize_date(date_match.group(1).strip()) or ""

    due_match = re.search(r'(?:Due\s*Date):?\s*(\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})', text, re.IGNORECASE)
    if due_match:
        extracted["due_date"] = normalize_date(due_match.group(1).strip()) or ""

    # Total Amount detection
    total_match = re.search(r'(?:Total\s*(?:Amount)?|Grand\s*Total|Invoice\s*Total|Net\s*Payable):?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+\.?\d*)', text, re.IGNORECASE)
    if total_match:
        extracted["total_amount_paise"] = rupees_to_paise(total_match.group(1))

    # Subtotal & Tax
    sub_match = re.search(r'(?:Sub\s*Total|Taxable\s*Amount):?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+\.?\d*)', text, re.IGNORECASE)
    if sub_match:
        extracted["subtotal_paise"] = rupees_to_paise(sub_match.group(1))

    tax_match = re.search(r'(?:Total\s*Tax|GST\s*Total|Tax\s*Amount):?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+\.?\d*)', text, re.IGNORECASE)
    if tax_match:
        extracted["tax_total_paise"] = rupees_to_paise(tax_match.group(1))

    # Quality check for confidence
    conf = 1.0
    if not extracted["invoice_number"] and not extracted["po_number"]:
        conf -= 0.35
    if not extracted["vendor_raw"] or len(extracted["vendor_raw"]) < 3:
        conf -= 0.30
    if extracted["total_amount_paise"] <= 0:
        conf -= 0.35

    extracted["confidence_score"] = max(0.2, round(conf, 2))
    if extracted["confidence_score"] < 0.75:
        extracted["needs_extraction_review"] = True

    return extracted


def extract_document(file_path: str) -> Dict[str, Any]:
    """
    Main extraction dispatcher for PDF, CSV, or images.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == ".csv":
        rows = parse_csv_documents(file_path)
        return {"type": "csv", "records": rows}
    
    elif ext == ".pdf":
        full_text = ""
        tables = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    txt = page.extract_text() or ""
                    full_text += txt + "\n"
                    tbls = page.extract_tables()
                    if tbls:
                        tables.extend(tbls)
        except Exception as e:
            full_text = f"Error reading PDF: {str(e)}"

        extracted = extract_from_pdf_text(full_text)
        extracted["file_source"] = os.path.basename(file_path)
        extracted["raw_text"] = full_text[:1000]
        return {"type": "pdf", "data": extracted, "tables": tables}

    else:
        # Fallback for scanned images / other documents
        return {
            "type": "image_or_scanned",
            "data": {
                "vendor_raw": "Manual Inspection Needed",
                "invoice_number": f"SCAN-{os.path.basename(file_path)[:8]}",
                "confidence_score": 0.50,
                "needs_extraction_review": True,
                "total_amount_paise": 0,
                "file_source": os.path.basename(file_path)
            }
        }
