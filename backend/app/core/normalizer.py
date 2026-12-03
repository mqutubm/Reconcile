"""
Normalization module for Reconcile.
Standardizes dates, currencies, units, and vendor names.
Example: 'Sharma Steel Traders' and 'SHARMA STEELTRADERS PVT. LTD.' are recognized as one vendor.
"""

import re
from datetime import datetime
from typing import Optional, List, Dict
from rapidfuzz import fuzz, process


# Common Indian & Global entity suffixes to strip for canonical base matching
LEGAL_SUFFIXES = [
    r'\bpvt\.?\s*ltd\.?',
    r'\bprivate\s+limited\b',
    r'\bltd\.?',
    r'\blimited\b',
    r'\bllp\b',
    r'\binc\.?',
    r'\bcorp\.?',
    r'\bcorporation\b',
    r'\bco\.?',
    r'\bcompany\b'
]

# Standard unit canonicalization
UNIT_SYNONYMS = {
    'pcs': 'pcs',
    'piece': 'pcs',
    'pieces': 'pcs',
    'nos': 'nos',
    'numbers': 'nos',
    'unit': 'units',
    'units': 'units',
    'kg': 'kg',
    'kgs': 'kg',
    'kilogram': 'kg',
    'kilograms': 'kg',
    'g': 'g',
    'grams': 'g',
    'm': 'm',
    'meter': 'm',
    'meters': 'm',
    'mtr': 'm',
    'box': 'box',
    'boxes': 'box',
    'pack': 'pack',
    'packets': 'pack',
    'mt': 'metric_ton',
    'metric ton': 'metric_ton',
    'metric tons': 'metric_ton',
    'ton': 'metric_ton',
    'tons': 'metric_ton',
    'tonnes': 'metric_ton',
    'ltr': 'ltr',
    'litre': 'ltr',
    'litres': 'ltr',
    'liter': 'ltr',
    'liters': 'ltr'
}


def clean_vendor_name(vendor: str) -> str:
    """Strip punctuation and legal suffixes to produce a simplified canonical key."""
    if not vendor:
        return ""
    text = vendor.lower().strip()
    
    # Remove punctuation
    text = re.sub(r'[,.\-_/\\()&]', ' ', text)
    
    # Strip common corporate suffixes
    for suffix in LEGAL_SUFFIXES:
        text = re.sub(suffix, ' ', text, flags=re.IGNORECASE)
    
    # Normalize whitespaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text


class VendorRegistry:
    """
    Maintains known vendor canonical names and resolves variations using fuzzy matching.
    """
    def __init__(self, known_vendors: Optional[List[str]] = None):
        self.known_vendors: List[str] = known_vendors or [
            "Sharma Steel Traders",
            "Apex Logistics India",
            "Titan Electricals Ltd",
            "Bharat Chemicals & Reagents",
            "Greenline Packaging Solutions",
            "Paramount Fasteners Pvt Ltd",
            "Sunrise Industrial Supplies",
            "Delta Cloud Computing Services",
            "Zenith Engineering Works",
            "Reliance Office Supplies"
        ]

    def register_vendor(self, vendor_name: str) -> str:
        """Register a vendor name if not present."""
        if not vendor_name:
            return ""
        norm = self.normalize_vendor(vendor_name)
        if norm not in self.known_vendors:
            self.known_vendors.append(vendor_name)
        return norm

    def normalize_vendor(self, raw_vendor: str, threshold: float = 78.0) -> str:
        """
        Normalize vendor name using exact match, cleaned token matching, or rapidfuzz.
        Returns the canonical vendor name.
        """
        if not raw_vendor:
            return "Unknown Vendor"
        
        raw_clean = clean_vendor_name(raw_vendor)
        
        # Check against existing known vendors
        best_match = None
        best_score = 0.0
        
        for canonical in self.known_vendors:
            canonical_clean = clean_vendor_name(canonical)
            
            # Exact clean match
            if raw_clean == canonical_clean:
                return canonical
            
            # Token sort ratio (handles word order and minor spelling differences)
            score_sort = fuzz.token_sort_ratio(raw_clean, canonical_clean)
            score_set = fuzz.token_set_ratio(raw_clean, canonical_clean)
            score = max(score_sort, score_set)
            
            if score > best_score:
                best_score = score
                best_match = canonical
        
        if best_match and best_score >= threshold:
            return best_match
        
        # If no match above threshold, title-case the cleaned raw string as new canonical
        return raw_vendor.strip().title()


# Global default registry instance
global_vendor_registry = VendorRegistry()


def normalize_vendor(vendor_name: str) -> str:
    """Normalize vendor using global registry."""
    return global_vendor_registry.normalize_vendor(vendor_name)


def normalize_unit(unit: str) -> str:
    """Normalize measurement unit to standard canonical token."""
    if not unit:
        return "pcs"
    clean = unit.lower().strip()
    return UNIT_SYNONYMS.get(clean, clean)


def normalize_date(date_str: str) -> Optional[str]:
    """
    Standardize various date formats to ISO YYYY-MM-DD.
    Supports formats:
    - 2026-05-15
    - 15/05/2026 or 15-05-2026 (DD-MM-YYYY)
    - 05/15/2026 (MM/DD/YYYY)
    - 15 May 2026 / 15-May-2026
    - May 15, 2026
    """
    if not date_str:
        return None
    
    clean = date_str.strip()
    
    # Already YYYY-MM-DD
    if re.match(r'^\d{4}-\d{2}-\d{2}$', clean):
        return clean
    
    patterns = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%m/%d/%Y",
        "%d %b %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%d-%b-%Y",
        "%d-%B-%Y"
    ]
    
    for pat in patterns:
        try:
            dt = datetime.strptime(clean, pat)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
            
    return clean
