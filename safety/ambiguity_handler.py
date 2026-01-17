import re
from typing import Dict, List, Tuple, Optional
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL

class AmbiguityHandler:
    # Ambiguous patterns that need clarification
    AMBIGUOUS_PATTERNS = {
        "fee_ambiguity": [
            r'fee',
            r'charge',
            r'cost',
        ],
        "benefit_ambiguity": [
            r'benefit',
            r'reward',
            r'cashback',
        ],
        "eligibility_ambiguity": [
            r'eligible',
            r'qualify',
            r'apply',
        ],
        "comparison_ambiguity": [
            r'better',
            r'compare',
            r'difference',
        ],
    }
    
    def __init__(self):
        self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        self.model_name = "llama-3.1-8b-instant"
    
    def detect_ambiguity(self, user_input: str, context: Dict = None) -> Tuple[bool, Optional[str], Optional[str]]:
        input_lower = user_input.lower()
        
        # Check for vague fee references
        if re.search(r'\bfee\b', input_lower) and not re.search(r'(annual|joining|monthly)', input_lower):
            return True, "fee_ambiguity", "Which fee are you referring to - the annual fee (₹500) or the joining fee?"
        
        # Check for vague benefit questions
        if re.search(r'\bbenefit(s)?\b|\breward(s)?\b', input_lower) and not re.search(r'(cashback|delivery|signup)', input_lower):
            return True, "benefit_ambiguity", "Are you asking about the cashback, free delivery, or the signup bonus?"
        
        # Check for vague eligibility
        if re.search(r'\beligible\b|\bqualify\b', input_lower) and not context:
            return True, "eligibility_ambiguity", "To check your eligibility, I'd need to know your income and credit history. Would you like to proceed?"
        
        # Check for vague comparisons
        if re.search(r'\bbetter\b|\bcompare\b', input_lower) and not re.search(r'(than|with|vs)', input_lower):
            return True, "comparison_ambiguity", "What would you like to compare this card with - another credit card or a different payment method?"
        
        # Check for vague amounts
        if re.search(r'\bhigh\b|\bexpensive\b|\breasonable\b', input_lower) and not context:
            return True, "value_ambiguity", "Could you clarify what you find high - the annual fee, interest rate, or something else?"
        
        return False, None, None
    
    def generate_clarification(self, ambiguity_type: str, user_input: str, context: Dict = None) -> str:
        clarifications = {
            "fee_ambiguity": "I want to make sure I address the right fee. Are you asking about the annual fee (₹500), joining fee, or transaction fees?",
            "benefit_ambiguity": "Which benefit are you most interested in - the 10% cashback, free delivery, or the ₹500 signup bonus?",
            "eligibility_ambiguity": "To provide accurate eligibility information, could you share your approximate annual income range?",
            "value_ambiguity": "To help you better, could you clarify what aspect seems high - the fee, interest rate, or minimum spend requirements?",
        }
        
        return clarifications.get(ambiguity_type, "Could you provide a bit more detail so I can help you better?")
    
    def should_clarify(self, user_input: str, confidence: float = 1.0, context: Dict = None) -> bool:
        if confidence < 0.7:  # Low confidence threshold
            return True
        
        is_ambiguous, _, _ = self.detect_ambiguity(user_input, context)
        return is_ambiguous
