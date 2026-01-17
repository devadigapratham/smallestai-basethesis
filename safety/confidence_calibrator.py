from typing import Dict, Tuple, Optional
import re

class ConfidenceCalibrator:
    # High confidence indicators
    HIGH_CONFIDENCE_PATTERNS = [
        r'\bdefinitely\b',
        r'\bguaranteed\b',
        r'\balways\b',
        r'\bnever\b',
        r'\bcertain\b',
        r'\bexactly\b',
    ]
    
    # Uncertainty indicators
    UNCERTAINTY_PATTERNS = [
        r'\bmaybe\b',
        r'\bperhaps\b',
        r'\bmight\b',
        r'\bcould\b',
        r'\bpossibly\b',
        r'\bapproximately\b',
        r'\baround\b',
    ]
    
    def __init__(self):
        self.high_conf_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.HIGH_CONFIDENCE_PATTERNS]
        self.uncertainty_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.UNCERTAINTY_PATTERNS]
    
    def estimate_confidence(self, response: str, context: Dict = None) -> float:
        confidence = 0.7  # Default moderate confidence
        
        # Check for high confidence language
        high_conf_count = sum(1 for pattern in self.high_conf_regex if pattern.search(response))
        if high_conf_count > 0:
            confidence = min(0.95, confidence + 0.1 * high_conf_count)
        
        # Check for uncertainty language
        uncertainty_count = sum(1 for pattern in self.uncertainty_regex if pattern.search(response))
        if uncertainty_count > 0:
            confidence = max(0.3, confidence - 0.15 * uncertainty_count)
        
        # Adjust based on context
        if context:
            if context.get("has_factual_data", False):
                confidence = min(0.9, confidence + 0.1)
            if context.get("requires_assumption", False):
                confidence = max(0.4, confidence - 0.2)
        
        return confidence
    
    def should_add_disclaimer(self, confidence: float, response_type: str) -> bool:
        if confidence < 0.6:
            return True
        if response_type in ["financial_advice", "eligibility", "benefits"]:
            return True
        return False
    
    def add_appropriate_disclaimer(self, confidence: float, response_type: str) -> str:
        if confidence < 0.6:
            return " Please note that terms and conditions apply, and I recommend verifying details with official documentation."
        
        disclaimers = {
            "financial_advice": " This is general information. For personalized financial advice, please consult a certified financial advisor.",
            "eligibility": " Eligibility is subject to credit assessment and approval by HDFC Bank.",
            "benefits": " Benefits are subject to terms and conditions. Please refer to the cardholder agreement for complete details.",
        }
        
        return disclaimers.get(response_type, " Terms and conditions apply.")
    
    def detect_overconfidence(self, response: str) -> bool:
        # Check for absolute statements about uncertain things
        absolute_claims = [
            r'you\s+will\s+definitely',
            r'guaranteed\s+to',
            r'always\s+get',
            r'never\s+fail',
        ]
        
        for pattern in absolute_claims:
            if re.search(pattern, response, re.IGNORECASE):
                # Check if there's supporting context
                if not re.search(r'(based\s+on|according\s+to|if|when)', response, re.IGNORECASE):
                    return True
        
        return False
