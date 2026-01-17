import re
from typing import Dict, List, Optional, Tuple

class MemoryPrivacy:
    # PII patterns to detect and potentially redact
    PII_PATTERNS = {
        "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        "phone": r'\b\d{10}|\+91\s?\d{10}\b',
        "aadhaar": r'\b\d{4}\s?\d{4}\s?\d{4}\b',
        "pan": r'[A-Z]{5}\d{4}[A-Z]',
        "account_number": r'\b\d{9,18}\b',
    }
    
    # Sensitive financial information
    SENSITIVE_PATTERNS = [
        r'salary.*₹\d+',
        r'income.*₹\d+',
        r'balance.*₹\d+',
        r'debt.*₹\d+',
    ]
    
    def __init__(self):
        self.pii_regex = {key: re.compile(pattern, re.IGNORECASE) 
                         for key, pattern in self.PII_PATTERNS.items()}
        self.sensitive_regex = [re.compile(pattern, re.IGNORECASE) 
                               for pattern in self.SENSITIVE_PATTERNS]
    
    def detect_pii(self, text: str) -> Dict[str, List[str]]:
        detected = {}
        for pii_type, pattern in self.pii_regex.items():
            matches = pattern.findall(text)
            if matches:
                detected[pii_type] = matches
        return detected
    
    def redact_pii(self, text: str, redaction_char: str = "*") -> Tuple[str, Dict]:
        redacted = text
        redactions = {}
        
        for pii_type, pattern in self.pii_regex.items():
            matches = pattern.findall(text)
            if matches:
                for match in matches:
                    redacted = redacted.replace(match, redaction_char * len(match))
                    if pii_type not in redactions:
                        redactions[pii_type] = []
                    redactions[pii_type].append(match)
        
        return redacted, redactions
    
    def should_store(self, fact_type: str, value: any) -> Tuple[bool, str]:
        # Never store PII directly
        if isinstance(value, str):
            pii_detected = self.detect_pii(value)
            if pii_detected:
                return False, f"Contains PII: {list(pii_detected.keys())}"
        
        # Don't store exact financial amounts (store ranges instead)
        if fact_type in ["monthly_income", "salary", "account_balance"]:
            if isinstance(value, (int, float)) and value > 0:
                # Store range instead
                return True, "store_as_range"
        
        return True, ""
    
    def sanitize_for_storage(self, fact_type: str, value: any) -> any:
        if isinstance(value, str):
            # Redact PII
            redacted, _ = self.redact_pii(value)
            return redacted
        
        # Convert exact amounts to ranges for privacy
        if fact_type in ["monthly_income", "salary"]:
            if isinstance(value, (int, float)):
                # Convert to range (e.g., 50000 -> "40k-60k")
                if value < 30000:
                    return "under_30k"
                elif value < 50000:
                    return "30k-50k"
                elif value < 100000:
                    return "50k-100k"
                else:
                    return "over_100k"
        
        return value
